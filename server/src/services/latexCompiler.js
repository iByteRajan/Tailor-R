const fs = require("fs/promises");
const path = require("path");
const os = require("os");
const crypto = require("crypto");
const { execFile } = require("child_process");
const { promisify } = require("util");

const execFileAsync = promisify(execFile);

const MAX_CACHE_ENTRIES = 30;
const pdfCache = new Map();

const getCacheKey = (latex) =>
    crypto.createHash("sha256").update(latex).digest("hex");

const getFromCache = (key) => {
    if (!pdfCache.has(key)) {
        return null;
    }

    // Refresh insertion order to maintain LRU eviction.
    const pdf = pdfCache.get(key);
    pdfCache.delete(key);
    pdfCache.set(key, pdf);
    return pdf;
};

const saveToCache = (key, pdf) => {
    if (pdfCache.has(key)) {
        pdfCache.delete(key);
    } else if (pdfCache.size >= MAX_CACHE_ENTRIES) {
        const oldestKey = pdfCache.keys().next().value;
        pdfCache.delete(oldestKey);
    }

    pdfCache.set(key, pdf);
};

const compileLatex = async (latex) => {
    const cacheKey = getCacheKey(latex);
    const cachedPdf = getFromCache(cacheKey);

    if (cachedPdf) {
        return {
            pdf: cachedPdf,
            cached: true
        };
    }

    const id = crypto.randomUUID();

    const workDir = path.join(
        os.tmpdir(),
        `resume-${id}`
    );

    await fs.mkdir(workDir, {
        recursive: true
    });

    const texPath = path.join(
        workDir,
        "resume.tex"
    );

    await fs.writeFile(
        texPath,
        latex,
        "utf-8"
    );

    try {
        await execFileAsync(
            "xelatex",
            [
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-output-directory",
                workDir,
                texPath
            ],
            {
                timeout: 30000
            }
        );

        const pdfPath = path.join(
            workDir,
            "resume.pdf"
        );

        const pdf =
            await fs.readFile(pdfPath);

        saveToCache(cacheKey, pdf);

        return {
            pdf,
            cached: false
        };

    } catch (error) {

        throw new Error(
            `LaTeX compilation failed:\n${
                error.stdout ||
                error.stderr ||
                error.message
            }`
        );
    } finally {
        await fs
            .rm(workDir, {
                recursive: true,
                force: true
            })
            .catch(() => {});
    }
};

module.exports = {
    compileLatex
};