const test = require("node:test");
const assert = require("node:assert/strict");

const { compileLatex } = require("../src/services/latexCompiler");

const MINIMAL_TEX = `\\documentclass[10pt,a4paper]{article}
\\pagenumbering{gobble}
\\begin{document}
Hello Tailor-R
\\end{document}
`;

test("compileLatex returns a valid PDF and serves subsequent identical calls from cache", async () => {
    const first = await compileLatex(MINIMAL_TEX);
    assert.equal(first.cached, false);
    assert.ok(Buffer.isBuffer(first.pdf));
    assert.equal(first.pdf.subarray(0, 4).toString("utf-8"), "%PDF");

    const start = Date.now();
    const second = await compileLatex(MINIMAL_TEX);
    const elapsedMs = Date.now() - start;

    assert.equal(second.cached, true);
    assert.ok(Buffer.isBuffer(second.pdf));
    assert.equal(second.pdf.subarray(0, 4).toString("utf-8"), "%PDF");
    assert.ok(second.pdf.equals(first.pdf));
    assert.ok(elapsedMs < 50, `Expected cache hit in <50ms, took ${elapsedMs}ms`);
});
