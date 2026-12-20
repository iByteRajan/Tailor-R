import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from langchain_chroma import Chroma
from langchain_core.embeddings import FakeEmbeddings

AI_SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.schemas.evidence import SelectedEvidence
from app.schemas.jd import JobAnalysis
from app.schemas.retrieval import RetrievalQueries
from app.schemas.tailored_resume import (
    TailoredAchievement,
    TailoredCodingProfile,
    TailoredEducation,
    TailoredExperience,
    TailoredProject,
    TailoredResume,
    TailoredSkills,
)
from app.services.rag.document_builder import build_resume_documents
from app.services.rag.rag_pipeline import run_resume_rag
from app.services.tailoring.evidence import prepare_evidence
from app.services.tailoring.evidence_validator import validate_selected_evidence
from app.services.tailoring.selected_evidence_resolver import resolve_selected_evidence
from app.services.tailoring.tailored_resume_validator import validate_tailored_resume
from app.services.tailoring.tailoring_pipeline import run_tailoring_pipeline


def _build_sample_master_resume():
    return {
        "personal": {
            "name": "Aarav Sharma",
            "email": "aarav@example.com",
        },
        "education": [
            {
                "_id": "6a8dcccb98ef778c42b464bb",
                "institution": "MMMUT",
                "degree": "B.Tech",
                "field": "Information Technology",
                "cgpa": "8.81",
                "description": "",
            }
        ],
        "experience": [],
        "projects": [
            {
                "_id": "6a8dcccb98ef778c42b464b8",
                "name": "VoteSetu",
                "description": "AI fact-checking suite",
                "technologies": ["Node.js", "Express.js", "MongoDB", "LangChain"],
                "bullets": ["Built a RAG pipeline for claim verification."],
            },
            {
                "_id": "6a8dcccb98ef778c42b464b9",
                "name": "CDC Website",
                "description": "Club management platform",
                "technologies": ["React.js", "Node.js", "Express.js", "MongoDB"],
                "bullets": ["Developed event management for 500+ students."],
            },
            {
                "_id": "6a8dcccb98ef778c42b464ba",
                "name": "Typos",
                "description": "Typing speed test platform",
                "technologies": ["React.js", "JavaScript", "CSS"],
                "bullets": ["Measured real-time WPM and accuracy."],
            },
        ],
        "skills": [
            {"_id": "6a8dcccb98ef778c42b464b3", "category": "Languages", "items": ["C++", "JavaScript", "Python"]},
            {"_id": "6a8dcccb98ef778c42b464b4", "category": "Web", "items": ["React.js", "Node.js", "Express.js"]},
            {"_id": "6a8dcccb98ef778c42b464b5", "category": "AI", "items": ["RAG", "LangChain", "LLMs"]},
            {"_id": "6a8dcccb98ef778c42b464b6", "category": "CS", "items": ["DSA", "OS"]},
            {"_id": "6a8dcccb98ef778c42b464b7", "category": "Tools", "items": ["Git", "GitHub"]},
        ],
        "achievements": [
            {"_id": "6a8dd3c798ef778c42b464ec", "title": "ICPC", "description": "Ranked 5th at university."},
            {"_id": "6a8dd3c798ef778c42b464ed", "title": "CodeChef Starters", "description": "Global Rank 208."},
            {"_id": "6a8dd3c798ef778c42b464ee", "title": "Syntax Siege", "description": "3rd among 300+."},
        ],
        "certifications": [],
        "codingProfiles": [
            {"_id": "6a8dd3c798ef778c42b464e9", "platform": "LeetCode", "username": "Shampie", "rating": 1679, "maxRating": 1679, "problemsSolved": 520, "contestsParticipated": 22},
            {"_id": "6a8dd3c798ef778c42b464ea", "platform": "CodeChef", "username": "ibyte_rajan", "rating": 1523, "maxRating": 1549, "problemsSolved": 249, "contestsParticipated": 51},
            {"_id": "6a8dd3c798ef778c42b464eb", "platform": "Codeforces", "username": "RJ0x", "rating": 1171, "maxRating": 1185, "problemsSolved": 206, "contestsParticipated": 15},
        ],
    }


def _all_sections_enabled_config(project_limit=3):
    return {
        "sections": {
            "summary": True,
            "education": True,
            "experience": True,
            "projects": True,
            "skills": True,
            "achievements": True,
            "certifications": True,
            "codingProfiles": True,
        },
        "limits": {
            "projects": project_limit,
        },
        "target_pages": 1,
        "instructions": [],
    }


class TestTailoringGuarantees(unittest.TestCase):

    def test_recovers_missing_sections_and_enforces_three_projects(self):
        master_resume = _build_sample_master_resume()
        config = _all_sections_enabled_config(project_limit=3)
        job_analysis = JobAnalysis(
            job_title="Backend Engineer",
            technologies=["Node.js", "Express.js", "MongoDB"],
        )

        # Simulate empty RAG context (all sections missed by retrieval)
        empty_rag_result = {
            "queries": RetrievalQueries().model_dump(),
            "context": {
                "projects": [],
                "experience": [],
                "skills": [],
                "achievements": [],
                "education": [],
                "certifications": [],
                "codingProfiles": [],
            },
        }

        # Simulate aggressive selector: duplicates project 1, drops education,
        # achievements, codingProfiles, and most skills
        bad_selection = SelectedEvidence(
            projects=[
                "6a8dcccb98ef778c42b464b8",
                "6a8dcccb98ef778c42b464b8",
            ],
            skills=["6a8dcccb98ef778c42b464b3"],
            education=[],
            achievements=[],
            codingProfiles=[],
        )

        # Simulate tailor dropping 1 project, typo-ing 1 ObjectId, dropping education,
        # returning empty bullets on matched project, and returning summary=None
        bad_tailored = TailoredResume(
            summary=None,
            projects=[
                TailoredProject(
                    source_id="6a8dcccb98ef778c42b464b8",
                    name="VoteSetu",
                    technologies=[],
                    bullets=[],
                ),
                TailoredProject(
                    # 1-char hex typo (ends in 0 instead of 9)
                    source_id="6a8dcccb98ef778c42b464b0",
                    name="CDC Website",
                    description="Tailored club website description",
                    technologies=["React.js", "Node.js"],
                    bullets=["Built tailored CDC platform."],
                ),
            ],
            skills=[
                TailoredSkills(
                    source_id="6a8dcccb98ef778c42b464b3",
                    category="Languages",
                    items=[],
                )
            ],
            education=[],
            achievements=[],
            codingProfiles=[],
        )

        with (
            patch("app.services.tailoring.tailoring_pipeline.parse_job_description", return_value=job_analysis),
            patch("app.services.tailoring.tailoring_pipeline.run_resume_rag", return_value=empty_rag_result),
            patch("app.services.tailoring.selection_pipeline.select_evidence", return_value=bad_selection),
            patch("app.services.tailoring.tailoring_pipeline.tailor_resume", return_value=bad_tailored),
        ):
            result = run_tailoring_pipeline(
                job_description="Hiring Backend Engineer with Node.js",
                user_id="user-1",
                resume_id="resume-1",
                config=config,
                master_resume=master_resume,
            )

        final = result["tailored_resume"]

        # Exact configured counts and enabled sections preserved
        self.assertEqual(len(final.projects), 3)
        self.assertEqual(
            {p.source_id for p in final.projects},
            {
                "6a8dcccb98ef778c42b464b8",
                "6a8dcccb98ef778c42b464b9",
                "6a8dcccb98ef778c42b464ba",
            },
        )
        # Empty subfields restored from master resume
        votesetu = next(p for p in final.projects if p.source_id == "6a8dcccb98ef778c42b464b8")
        self.assertGreater(len(votesetu.bullets), 0)
        self.assertGreater(len(votesetu.technologies), 0)
        # Typo'd project kept tailored wording with corrected source_id
        cdc = next(p for p in final.projects if p.source_id == "6a8dcccb98ef778c42b464b9")
        self.assertEqual(cdc.bullets, ["Built tailored CDC platform."])

        self.assertEqual(len(final.education), 1)
        self.assertEqual(len(final.skills), 5)
        languages = next(s for s in final.skills if s.category == "Languages")
        self.assertEqual(languages.items, ["C++", "JavaScript", "Python"])
        self.assertEqual(len(final.achievements), 3)
        self.assertEqual(len(final.codingProfiles), 3)
        self.assertEqual(len(final.experience), 0)
        self.assertEqual(len(final.certifications), 0)
        self.assertIsInstance(final.summary, str)
        self.assertTrue(final.summary.strip())

    def test_project_limit_variations(self):
        # 5 master projects
        master_projects = [
            {
                "_id": f"p{i}",
                "name": f"Project {i}",
                "technologies": ["Python"],
                "bullets": [f"Built project {i}."],
            }
            for i in range(1, 6)
        ]
        master_resume = {"projects": master_projects}

        def run_with_limit(projects, limit):
            mr = {"projects": projects}
            cfg = _all_sections_enabled_config(project_limit=limit)
            evidence = prepare_evidence(context={}, config=cfg, master_resume=mr)
            selected = validate_selected_evidence(SelectedEvidence(projects=[]), evidence, cfg)
            resolved = resolve_selected_evidence(selected, evidence)
            return validate_tailored_resume(TailoredResume(), resolved, cfg, master_resume=mr)

        self.assertEqual(len(run_with_limit(master_projects, 3).projects), 3)
        self.assertEqual(len(run_with_limit(master_projects[:2], 3).projects), 2)
        self.assertEqual(len(run_with_limit(master_projects, 1).projects), 1)
        self.assertEqual(len(run_with_limit(master_projects[:4], None).projects), 4)
        self.assertEqual(len(run_with_limit(master_projects, 0).projects), 0)

    def test_disabled_sections_always_excluded(self):
        master_resume = _build_sample_master_resume()
        config = {
            "sections": {
                "summary": False,
                "education": False,
                "experience": True,
                "projects": False,
                "skills": True,
                "achievements": True,
                "certifications": True,
                "codingProfiles": False,
            },
            "limits": {"projects": 3},
        }
        evidence = prepare_evidence(context={}, config=config, master_resume=master_resume)
        self.assertEqual(evidence["education"], [])
        self.assertEqual(evidence["projects"], [])
        self.assertEqual(evidence["codingProfiles"], [])

        selected = validate_selected_evidence(
            SelectedEvidence(
                education=["6a8dcccb98ef778c42b464bb"],
                projects=["6a8dcccb98ef778c42b464b8"],
                codingProfiles=["6a8dd3c798ef778c42b464e9"],
            ),
            evidence,
            config,
        )
        resolved = resolve_selected_evidence(selected, evidence)
        llm_output = TailoredResume(
            summary="Should be removed",
            education=[
                TailoredEducation(
                    source_id="6a8dcccb98ef778c42b464bb",
                    institution="MMMUT",
                    degree="B.Tech",
                )
            ],
            projects=[
                TailoredProject(
                    source_id="6a8dcccb98ef778c42b464b8",
                    name="VoteSetu",
                )
            ],
            codingProfiles=[
                TailoredCodingProfile(
                    source_id="6a8dd3c798ef778c42b464e9",
                    platform="LeetCode",
                    username="Shampie",
                )
            ],
        )

        final = validate_tailored_resume(llm_output, resolved, config, master_resume=master_resume)
        self.assertIsNone(final.summary)
        self.assertEqual(final.education, [])
        self.assertEqual(final.projects, [])
        self.assertEqual(final.codingProfiles, [])
        self.assertEqual(len(final.skills), 5)
        self.assertEqual(len(final.achievements), 3)

    def test_blank_placeholders_skipped_without_shifting_fallback_indices(self):
        master_resume = {
            "education": [
                {"institution": "", "degree": "", "field": "", "cgpa": "", "description": ""},
                {"institution": "IIT Delhi", "degree": "B.Tech", "field": "CS", "cgpa": "9.0"},
            ],
            "projects": [
                {"name": "   ", "description": "", "technologies": [], "bullets": []},
                {"name": "Real Project 1", "description": "Valid", "technologies": ["Python"], "bullets": ["Done"]},
                {"name": "Real Project 2", "description": "Valid", "technologies": ["Go"], "bullets": ["Done"]},
            ],
        }

        docs = build_resume_documents(master_resume, user_id="u1", resume_id="r1")
        edu_docs = [d for d in docs if d.metadata["section"] == "education"]
        proj_docs = [d for d in docs if d.metadata["section"] == "projects"]

        self.assertEqual(len(edu_docs), 1)
        self.assertEqual(edu_docs[0].metadata["item_id"], "education-1")
        self.assertEqual([d.metadata["item_id"] for d in proj_docs], ["project-1", "project-2"])

        cfg = _all_sections_enabled_config(project_limit=2)
        evidence = prepare_evidence(context={}, config=cfg, master_resume=master_resume, user_id="u1", resume_id="r1")
        selected = validate_selected_evidence(SelectedEvidence(), evidence, cfg)
        resolved = resolve_selected_evidence(selected, evidence)
        final = validate_tailored_resume(TailoredResume(), resolved, cfg, master_resume=master_resume)

        self.assertEqual([p.source_id for p in final.projects], ["project-1", "project-2"])
        self.assertEqual([e.source_id for e in final.education], ["education-1"])

    def test_run_resume_rag_handles_empty_queries_and_more_than_three_items(self):
        master_resume = _build_sample_master_resume()
        # Add extra projects so total = 6 (> 3)
        for idx in range(4, 7):
            master_resume["projects"].append({
                "_id": f"proj-extra-{idx}",
                "name": f"Extra Project {idx}",
                "description": "Additional software project",
                "technologies": ["Python", "FastAPI"],
                "bullets": [f"Implemented feature {idx}."],
            })

        docs = build_resume_documents(master_resume, user_id="u-rag", resume_id="r-rag")
        vector_store = Chroma(
            collection_name="test_tailoring_rag_guarantee",
            embedding_function=FakeEmbeddings(size=16),
        )
        vector_store.add_documents(docs)

        job_analysis = JobAnalysis(job_title="Full Stack Engineer", technologies=["React", "Node.js"])
        config = _all_sections_enabled_config(project_limit=6)

        with (
            patch("app.services.rag.rag_pipeline.generate_retrieval_queries", return_value=RetrievalQueries()),
            patch("app.services.rag.retriever.get_vector_store", return_value=vector_store),
        ):
            rag_result = run_resume_rag(
                job_analysis=job_analysis,
                user_id="u-rag",
                resume_id="r-rag",
                config=config,
                master_resume=master_resume,
            )

        context = rag_result["context"]
        self.assertEqual(len(context["projects"]), 6)
        self.assertEqual(len(context["skills"]), 5)
        self.assertEqual(len(context["education"]), 1)
        self.assertEqual(len(context["achievements"]), 3)
        self.assertEqual(len(context["codingProfiles"]), 3)


if __name__ == "__main__":
    unittest.main()
