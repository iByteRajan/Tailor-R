const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

// templateRenderer resolves templates relative to process.cwd()/templates
process.chdir(path.resolve(__dirname, ".."));

const {
    renderTemplate,
    resolveResumeData
} = require("../src/services/templateRenderer");

const createMasterResume = () => ({
    personal: {
        name: "Aarav Sharma",
        email: "aarav@example.com",
        phone: "+91 9999999999",
        location: "India",
        github: "https://github.com/aarav"
    },
    education: [
        {
            _id: "edu-1",
            institution: "MMMUT",
            degree: "B.Tech",
            field: "Information Technology",
            startDate: "2022",
            endDate: "2026",
            cgpa: "8.81"
        },
        {
            // No _id -> exercises fallback ID "education-1"
            institution: "Fallback High School",
            degree: "XII",
            field: "Science",
            startDate: "2020",
            endDate: "2022",
            cgpa: "95%"
        }
    ],
    experience: [
        {
            company: "Acme Corp",
            role: "SWE Intern",
            location: "Remote",
            startDate: "May 2025",
            endDate: "Aug 2025",
            bullets: ["Built backend APIs in Node.js."]
        }
    ],
    projects: [
        {
            _id: "proj-1",
            name: "VoteSetu",
            description: "Original VoteSetu description",
            technologies: ["Node.js", "MongoDB"],
            bullets: ["Original VoteSetu bullet"],
            github: "https://github.com/aarav/votesetu"
        },
        {
            _id: "proj-2",
            name: "CDC Website",
            description: "Club website",
            technologies: ["React.js", "Express.js"],
            bullets: ["Original CDC bullet"]
        },
        {
            // No _id -> exercises fallback ID "project-2"
            name: "Typos",
            description: "Typing speed platform",
            technologies: ["React.js", "JavaScript"],
            bullets: ["Measured WPM in real time"]
        }
    ],
    skills: [
        {
            _id: "skill-1",
            category: "Languages",
            items: ["C++", "JavaScript", "Python"]
        }
    ],
    achievements: [
        {
            _id: "ach-1",
            title: "ICPC",
            description: "Ranked 5th at university"
        }
    ],
    certifications: [
        {
            name: "AWS Cloud Practitioner",
            issuer: "Amazon",
            date: "2025"
        }
    ],
    codingProfiles: [
        {
            platform: "LeetCode",
            username: "Shampie",
            url: "https://leetcode.com/u/Shampie",
            rating: 1679,
            maxRating: 1679,
            problemsSolved: 520,
            contestsParticipated: 22
        }
    ]
});

test("resolveResumeData matches both _id and fallback index IDs and protects empty arrays", () => {
    const master = createMasterResume();
    const tailored = {
        summary: "Software engineer building full-stack systems.",
        education: [
            { source_id: "edu-1", institution: "MMMUT", degree: "B.Tech" },
            { source_id: "education-1", institution: "Fallback High School", degree: "XII" }
        ],
        experience: [
            { source_id: "experience-0", role: "SWE Intern", company: "Acme Corp", bullets: [] }
        ],
        projects: [
            { source_id: "proj-1", name: "VoteSetu", description: "  ", technologies: [], bullets: [] },
            { source_id: "proj-2", name: "CDC Website", description: "Tailored CDC", technologies: ["React.js"], bullets: ["Tailored bullet"] },
            { source_id: "project-2", name: "Typos", technologies: [], bullets: [] }
        ],
        skills: [
            { source_id: "skill-1", category: "Languages", items: [] }
        ],
        achievements: [
            { source_id: "ach-1", title: "ICPC", description: "" }
        ],
        certifications: [
            { source_id: "certification-0", name: "AWS Cloud Practitioner" }
        ],
        codingProfiles: [
            { source_id: "codingProfile-0", platform: "LeetCode", username: "Shampie" }
        ]
    };

    const resolved = resolveResumeData(master, tailored);

    assert.equal(resolved.education.length, 2);
    assert.equal(resolved.experience.length, 1);
    assert.deepEqual(resolved.experience[0].bullets, ["Built backend APIs in Node.js."]);
    assert.equal(resolved.projects.length, 3);
    assert.equal(resolved.projects[0].description, "Original VoteSetu description");
    assert.deepEqual(resolved.projects[0].technologies, ["Node.js", "MongoDB"]);
    assert.deepEqual(resolved.projects[0].bullets, ["Original VoteSetu bullet"]);
    assert.equal(resolved.projects[1].description, "Tailored CDC");
    assert.deepEqual(resolved.projects[1].bullets, ["Tailored bullet"]);
    assert.equal(resolved.projects[2].name, "Typos");
    assert.deepEqual(resolved.projects[2].bullets, ["Measured WPM in real time"]);
    assert.deepEqual(resolved.skills[0].items, ["C++", "JavaScript", "Python"]);
    assert.equal(resolved.achievements[0].description, "Ranked 5th at university");
    assert.equal(resolved.certifications.length, 1);
    assert.equal(resolved.codingProfiles.length, 1);
});

test("renderTemplate renders all enabled sections across classic and modern templates", async () => {
    const master = createMasterResume();
    const tailored = {
        summary: "Full-stack developer focused on Node.js and React.",
        education: [
            { source_id: "edu-1", institution: "MMMUT", degree: "B.Tech" }
        ],
        experience: [],
        projects: [
            { source_id: "proj-1", name: "VoteSetu", technologies: ["Node.js"], bullets: ["Built RAG"] },
            { source_id: "proj-2", name: "CDC Website", technologies: ["React.js"], bullets: ["Built portal"] },
            { source_id: "project-2", name: "Typos", technologies: ["JavaScript"], bullets: ["Built WPM tracker"] }
        ],
        skills: [
            { source_id: "skill-1", category: "Languages", items: ["C++", "Python"] }
        ],
        achievements: [
            { source_id: "ach-1", title: "ICPC", description: "5th rank" }
        ],
        certifications: [],
        codingProfiles: [
            { source_id: "codingProfile-0", platform: "LeetCode", username: "Shampie" }
        ]
    };

    for (const templateId of ["classic", "modern"]) {
        const latex = await renderTemplate(templateId, master, tailored);
        assert.match(latex, /\\section\{Summary\}/);
        assert.match(latex, /\\section\{Education\}/);
        assert.match(latex, /MMMUT/);
        assert.match(latex, /\\section\{Projects\}/);
        assert.match(latex, /VoteSetu/);
        assert.match(latex, /CDC Website/);
        assert.match(latex, /Typos/);
        assert.match(latex, /\\section\{Technical Skills\}/);
        assert.match(latex, /\\section\{Achievements\}/);
        assert.match(latex, /\\section\{Coding Profiles\}/);
        assert.doesNotMatch(latex, /\\section\{Experience\}/);
        assert.doesNotMatch(latex, /\\section\{Certifications\}/);
    }
});

test("renderTemplate omits disabled sections completely", async () => {
    const master = createMasterResume();
    const tailored = {
        summary: null,
        education: [],
        experience: [],
        projects: [],
        skills: [
            { source_id: "skill-1", category: "Languages", items: ["C++"] }
        ],
        achievements: [],
        certifications: [],
        codingProfiles: []
    };

    const latex = await renderTemplate("classic", master, tailored);
    assert.doesNotMatch(latex, /\\section\{Summary\}/);
    assert.doesNotMatch(latex, /\\section\{Education\}/);
    assert.doesNotMatch(latex, /\\section\{Projects\}/);
    assert.doesNotMatch(latex, /\\section\{Coding Profiles\}/);
    assert.match(latex, /\\section\{Technical Skills\}/);
});
