const fs = require("fs/promises");
const path = require("path");
const os = require("os");
const { execFile } = require("child_process");
const { promisify } = require("util");

const execFileAsync = promisify(execFile);

const SERVER_ROOT = path.resolve(__dirname, "..");
const REPO_ROOT = path.resolve(SERVER_ROOT, "..");
const OUTPUT_DIR = path.join(REPO_ROOT, "client", "public", "previews");

// templateRenderer resolves templates relative to process.cwd()/templates
process.chdir(SERVER_ROOT);

const { renderTemplate } = require("../src/services/templateRenderer");

const TEMPLATES = [
    { id: "modern", slug: "modern" },
    { id: "classic", slug: "classic" },
    { id: "creative", slug: "creative" },
    { id: "alta", slug: "alta" },
    { id: "emerald executive", slug: "emerald-executive" },
    { id: "awesome", slug: "awesome" },
    { id: "professional", slug: "professional" },
    { id: "midnight minimal", slug: "midnight-minimal" },
    { id: "midnight sidebar", slug: "midnight-sidebar" }
];

const SAMPLE_RESUME = {
    personal: {
        name: "Alex Rivera",
        email: "alex.rivera@example.com",
        phone: "+1 (415) 555-0198",
        location: "San Francisco, CA",
        linkedin: "https://linkedin.com/in/alexrivera",
        github: "https://github.com/alexrivera",
        portfolio: "https://alexrivera.dev"
    },
    summary:
        "Software Engineer building scalable full-stack web apps, low-latency REST APIs, and retrieval-augmented AI systems.",
    education: [
        {
            institution: "University of California, Berkeley",
            degree: "B.S.",
            field: "Computer Science",
            startDate: "Aug 2020",
            endDate: "May 2024",
            cgpa: "3.88 / 4.0",
            description: ""
        }
    ],
    experience: [
        {
            company: "Northstar Cloud",
            role: "Software Engineer",
            location: "San Francisco, CA",
            startDate: "Jul 2024",
            endDate: "Present",
            bullets: [
                "Architected Node.js microservices serving 120K+ monthly active users with 99.95% uptime.",
                "Cut p95 API latency by 38% via Redis caching, MongoDB indexing, and batched PostgreSQL reads."
            ]
        },
        {
            company: "BrightPath Labs",
            role: "Software Engineering Intern",
            location: "Seattle, WA",
            startDate: "Jun 2023",
            endDate: "Sep 2023",
            bullets: [
                "Built React.js analytics dashboards used daily by 1,500+ enterprise customers.",
                "Shipped JWT-authenticated REST APIs with automated integration tests."
            ]
        }
    ],
    projects: [
        {
            name: "DocuMind — AI Knowledge Workspace",
            description: "RAG platform for semantic search and citation-backed Q&A over PDF and Markdown docs.",
            technologies: ["React.js", "Node.js", "MongoDB", "FastAPI", "LangChain", "ChromaDB"],
            bullets: [
                "Built a multi-stage RAG pipeline with embeddings and vector search for grounded answers.",
                "Created streaming React UI and REST APIs for managing workspaces and citations."
            ],
            github: "https://github.com/alexrivera/documind",
            liveUrl: "https://documind.example.com"
        },
        {
            name: "QueueForge — Distributed Job Scheduler",
            description: "Async task queue with delayed jobs, backoff retries, and dead-letter monitoring.",
            technologies: ["Node.js", "TypeScript", "Redis", "PostgreSQL", "Docker"],
            bullets: [
                "Engineered a worker pool processing 2,000+ jobs/sec using atomic Redis Lua scripts.",
                "Added idempotency keys, PostgreSQL audit logs, and Prometheus metrics."
            ],
            github: "https://github.com/alexrivera/queueforge",
            liveUrl: "https://queueforge.example.com"
        }
    ],
    skills: [
        { category: "Languages", items: ["JavaScript", "TypeScript", "Python", "C++", "SQL"] },
        { category: "Frontend", items: ["React.js", "Vite", "Tailwind CSS", "HTML5", "CSS3"] },
        { category: "Backend & Data", items: ["Node.js", "Express.js", "FastAPI", "MongoDB", "PostgreSQL", "Redis"] },
        { category: "AI & DevOps", items: ["RAG", "LangChain", "LLMs", "ChromaDB", "Docker", "GitHub Actions", "AWS"] }
    ],
    achievements: [
        {
            title: "CalHacks Winner",
            description: "Placed 1st out of 120+ teams for building an AI-assisted accessibility reader in 36 hours."
        },
        {
            title: "ICPC Regional Finalist",
            description: "Ranked in the top 15% at the collegiate regional competitive programming contest."
        }
    ],
    certifications: [
        {
            name: "AWS Certified Cloud Practitioner",
            issuer: "Amazon Web Services",
            date: "May 2024"
        },
        {
            name: "LangChain for LLM Application Development",
            issuer: "DeepLearning.AI",
            date: "Nov 2024"
        }
    ],
    codingProfiles: [
        {
            platform: "LeetCode",
            username: "alexrivera",
            url: "https://leetcode.com/u/alexrivera",
            rating: 1842,
            maxRating: 1895,
            problemsSolved: 640,
            contestsParticipated: 34
        },
        {
            platform: "Codeforces",
            username: "arivera_cf",
            url: "https://codeforces.com/profile/arivera_cf",
            rating: 1485,
            maxRating: 1520,
            problemsSolved: 310,
            contestsParticipated: 26
        }
    ]
};

const runXelatex = async (workDir, texPath) => {
    const args = [
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-output-directory",
        workDir,
        texPath
    ];

    await execFileAsync("xelatex", args, { timeout: 45000 });
};

const generatePreview = async ({ id, slug }) => {
    const workDir = await fs.mkdtemp(path.join(os.tmpdir(), `tpl-preview-${slug}-`));
    const texPath = path.join(workDir, "resume.tex");
    const pdfPath = path.join(workDir, "resume.pdf");
    const outPath = path.join(OUTPUT_DIR, `${slug}.png`);

    try {
        const latex = await renderTemplate(id, SAMPLE_RESUME, null);
        await fs.writeFile(texPath, latex, "utf-8");

        // Run twice so TikZ remember picture/overlay elements (e.g. midnight sidebar) align properly.
        await runXelatex(workDir, texPath);
        await runXelatex(workDir, texPath);

        await execFileAsync(
            "sips",
            ["-s", "format", "png", "-Z", "1200", pdfPath, "--out", outPath],
            { timeout: 30000 }
        );

        const stats = await fs.stat(outPath);
        return { id, slug, outPath, bytes: stats.size };
    } finally {
        await fs.rm(workDir, { recursive: true, force: true });
    }
};

const main = async () => {
    await fs.mkdir(OUTPUT_DIR, { recursive: true });

    let failed = 0;

    for (const template of TEMPLATES) {
        try {
            const result = await generatePreview(template);
            const kb = (result.bytes / 1024).toFixed(1);
            console.log(`Generated ${result.slug}.png (${kb} KB) for "${result.id}"`);
        } catch (error) {
            failed += 1;
            const detail = error.stdout || error.stderr || error.message;
            console.error(`Failed "${template.id}":\n${String(detail).split("\n").slice(-15).join("\n")}`);
        }
    }

    if (failed > 0) {
        console.error(`\n${failed} template preview(s) failed.`);
        process.exit(1);
    }

    console.log(`\nSuccessfully generated ${TEMPLATES.length} template previews in ${OUTPUT_DIR}`);
};

main();
