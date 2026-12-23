import React, {
    useEffect,
    useState,
    useRef,
    useCallback
} from "react";

import {
    useSearchParams,
    useNavigate
} from "react-router-dom";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import LatexEditor from "../components/LatexEditor";
import PdfPreview from "../components/PdfPreview";

const templateNames = {
    modern: "Modern",
    classic: "Classic",
    creative: "Creative"
};

// -------------------------------------------------------
// Minimal in-modal loading animation shown while tailoring
// -------------------------------------------------------
const STEPS = [
    "Analyzing job description...",
    "Matching your experience...",
    "Selecting best content...",
    "Polishing the language...",
    "Assembling your resume...",
];

const TailoringLoader = () => {
    const [step, setStep] = React.useState(0);
    React.useEffect(() => {
        const t = setInterval(() => setStep(s => (s + 1) % STEPS.length), 1800);
        return () => clearInterval(t);
    }, []);

    return (
        <div className="flex flex-col items-center justify-center py-8 gap-5">
            {/* Animated dots */}
            <div className="flex items-end gap-2 h-8">
                {[0, 1, 2].map((i) => (
                    <div
                        key={i}
                        className="w-3 h-3 rounded-full bg-indigo-500"
                        style={{
                            animation: `tailorBounce 1.2s ease-in-out ${i * 0.2}s infinite`,
                        }}
                    />
                ))}
            </div>
            {/* Step text */}
            <div className="text-center">
                <p
                    key={step}
                    className="text-base font-semibold text-slate-800"
                    style={{ animation: "tailorFade 0.4s ease" }}
                >
                    {STEPS[step]}
                </p>
                <p className="text-xs text-slate-400 mt-1">AI is working its magic ✨</p>
            </div>
            {/* Progress bar */}
            <div className="w-48 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                <div
                    className="h-full rounded-full"
                    style={{
                        background: "linear-gradient(90deg, #6366f1, #a855f7, #ec4899)",
                        backgroundSize: "200% 100%",
                        animation: "tailorShimmer 1.8s linear infinite",
                    }}
                />
            </div>
            <style>{`
                @keyframes tailorBounce {
                    0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
                    30% { transform: translateY(-12px); opacity: 1; }
                }
                @keyframes tailorFade {
                    from { opacity: 0; transform: translateY(6px); }
                    to   { opacity: 1; transform: translateY(0); }
                }
                @keyframes tailorShimmer {
                    0%   { background-position: 200% 0; width: 30%; }
                    50%  { background-position: 0% 0;   width: 80%; }
                    100% { background-position: -200% 0; width: 30%; }
                }
            `}</style>
        </div>
    );
};

const defaultSections = {
    summary: true,
    education: true,
    experience: true,
    projects: true,
    skills: true,
    achievements: true,
    certifications: true,
    codingProfiles: true
};

const ResumeStudio = () => {
    const [searchParams] =
        useSearchParams();

    const navigate = useNavigate();
    const { user } = useAuth();

    const guideStorageKey =
        `tailor_studio_guide_seen_${user?.id || user?._id || user?.email || "guest"}`;

    const templateId =
        searchParams.get("template") ||
        "modern";

    const templateName =
        templateNames[templateId] ||
        templateId;

    // =========================
    // RESUME STATE
    // =========================

    const [latex, setLatex] =
        useState("");

    const [pdfUrl, setPdfUrl] =
        useState(null);

    const [
        tailoredResume,
        setTailoredResume
    ] = useState(null);

    // =========================
    // GENERATION STATE
    // =========================

    const [generating, setGenerating] =
        useState(false);

    const [isTailoring, setIsTailoring] =
        useState(false);

    const [compiling, setCompiling] =
        useState(false);

    // =========================
    // TAILORING MODAL STATE
    // =========================

    const [
        showTailoringPanel,
        setShowTailoringPanel
    ] = useState(false);

    const [
        jobDescription,
        setJobDescription
    ] = useState("");

    const [
        projectLimit,
        setProjectLimit
    ] = useState(2);

    const [
        sections,
        setSections
    ] = useState(
        defaultSections
    );

    const [
        instructions,
        setInstructions
    ] = useState("");

    // =========================
    // FIRST-TIME GUIDE STATE
    // =========================

    const tailorButtonRef =
        useRef(null);

    const [
        showTailorGuide,
        setShowTailorGuide
    ] = useState(false);

    const [
        hasInitialRenderFinished,
        setHasInitialRenderFinished
    ] = useState(false);

    const [
        tailorBtnRect,
        setTailorBtnRect
    ] = useState(null);

    const dismissTailorGuide =
        useCallback(() => {
            setShowTailorGuide(false);
            try {
                localStorage.setItem(
                    guideStorageKey,
                    "true"
                );
            } catch {
                // Ignore storage errors in restricted environments
            }
        }, [guideStorageKey]);

    const openTailoringPanel =
        useCallback(() => {
            dismissTailorGuide();
            setShowTailoringPanel(true);
        }, [dismissTailorGuide]);

    // =========================
    // RESIZER STATE
    // =========================

    const [leftWidth, setLeftWidth] =
        useState(50);

    const [isResizing, setIsResizing] =
        useState(false);

    const containerRef =
        useRef(null);

    const startResizing =
        useCallback(
            () => setIsResizing(true),
            []
        );

    const stopResizing =
        useCallback(
            () => setIsResizing(false),
            []
        );

    const resize =
        useCallback(
            (e) => {
                if (
                    isResizing &&
                    containerRef.current
                ) {
                    const containerRect =
                        containerRef.current.getBoundingClientRect();

                    const newWidth =
                        ((e.clientX -
                            containerRect.left) /
                            containerRect.width) *
                        100;

                    if (
                        newWidth > 20 &&
                        newWidth < 80
                    ) {
                        setLeftWidth(
                            newWidth
                        );
                    }
                }
            },
            [isResizing]
        );

    useEffect(() => {
        if (isResizing) {
            window.addEventListener(
                "mousemove",
                resize
            );

            window.addEventListener(
                "mouseup",
                stopResizing
            );
        }

        return () => {
            window.removeEventListener(
                "mousemove",
                resize
            );

            window.removeEventListener(
                "mouseup",
                stopResizing
            );
        };
    }, [
        isResizing,
        resize,
        stopResizing
    ]);

    // =========================
    // COMPILE LATEX
    // =========================

    const compileLatex = async (
        latexToCompile
    ) => {
        if (!latexToCompile) {
            return;
        }

        try {
            setCompiling(true);

            const response =
                await api.post(
                    "/render/compile",
                    {
                        latex:
                            latexToCompile
                    },
                    {
                        responseType:
                            "blob"
                    }
                );

            const blob = new Blob(
                [response.data],
                {
                    type:
                        "application/pdf"
                }
            );

            const url =
                URL.createObjectURL(
                    blob
                );

            setPdfUrl(
                (previousUrl) => {
                    if (previousUrl) {
                        URL.revokeObjectURL(
                            previousUrl
                        );
                    }

                    return url;
                }
            );
        } catch (error) {
            console.error(
                "Compilation error:",
                error
            );

            alert(
                "Failed to compile the LaTeX resume."
            );
        } finally {
            setCompiling(false);
        }
    };

    // =========================
    // RENDER RESUME
    // =========================

    const renderResume = async (
        tailored = null
    ) => {
        const response =
            await api.post(
                "/render",
                {
                    templateId,
                    tailoredResume:
                        tailored
                }
            );

        const generatedLatex =
            response.data.latex;

        setLatex(
            generatedLatex
        );

        await compileLatex(
            generatedLatex
        );


        return generatedLatex;
    };

    // =========================
    // GENERATE MASTER RESUME
    // =========================

    const generateMasterResume =
        async () => {
            try {
                setGenerating(true);
                setPdfUrl((previousUrl) => {
                    if (previousUrl) {
                        URL.revokeObjectURL(previousUrl);
                    }
                    return null;
                });
                await renderResume(
                    null
                );
            } catch (error) {
                console.error(
                    "Resume rendering error:",
                    error
                );

                alert(
                    "Failed to generate the resume."
                );
            } finally {
                setGenerating(false);
                setHasInitialRenderFinished(true);
            }
        };

    // =========================
    // TAILOR RESUME
    // =========================

    const tailorResume =
        async () => {
            if (
                !jobDescription.trim()
            ) {
                alert(
                    "Please enter a job description."
                );

                return;
            }

            const trimmedProjectLimit = String(projectLimit ?? "").trim();
            let parsedProjectLimit = null;

            if (trimmedProjectLimit !== "") {
                const numericLimit = Number(trimmedProjectLimit);
                if (!Number.isInteger(numericLimit) || numericLimit < 1) {
                    alert(
                        "Please enter a valid whole number (1 or greater) for projects, or leave it empty for no limit."
                    );
                    return;
                }
                parsedProjectLimit = numericLimit;
            }

            try {
                setGenerating(true);

                const config = {
                    sections: {
                        ...sections
                    },

                    limits: {
                        projects: parsedProjectLimit
                    },

                    target_pages: 1,

                    instructions:
                        instructions
                            .split("\n")
                            .map(
                                (item) =>
                                    item.trim()
                            )
                            .filter(
                                Boolean
                            )
                };

                // =========================
                // 1. AI TAILORING
                // =========================

                const tailoringResponse =
                    await api.post(
                        "/tailoring/generate",
                        {
                            jobDescription:
                                jobDescription,
                            config
                        }
                    );

                const generatedTailoredResume =
                    tailoringResponse.data
                        .tailored_resume;

                if (
                    !generatedTailoredResume
                ) {
                    throw new Error(
                        "Tailoring service returned no resume."
                    );
                }

                setTailoredResume(
                    generatedTailoredResume
                );

                // =========================
                // 2. RENDER TAILORED RESUME
                // =========================

                await renderResume(
                    generatedTailoredResume
                );

                // Overlay is dismissed once
                // generation completes.
                setShowTailoringPanel(
                    false
                );
            } catch (error) {
                console.error(
                    "Tailoring error:",
                    error
                );

                console.error(
                    "Response:",
                    error.response?.data
                );

                alert(
                    error.response?.data
                        ?.message ||
                    error.response?.data
                        ?.detail ||
                    "Failed to tailor the resume."
                );
            } finally {
                setGenerating(false);
                setIsTailoring(false);
            }
        };

    // =========================
    // TEMPLATE CHANGE
    // =========================

    useEffect(() => {
        generateMasterResume();
    }, [templateId]);

    // =========================
    // SECTION TOGGLE
    // =========================

    const toggleSection =
        (sectionName) => {
            setSections(
                (previous) => ({
                    ...previous,
                    [sectionName]:
                        !previous[
                        sectionName
                        ]
                })
            );
        };

    // =========================
    // FIRST-TIME TAILOR GUIDE
    // =========================

    useEffect(() => {
        if (
            !hasInitialRenderFinished ||
            generating ||
            compiling ||
            showTailoringPanel
        ) {
            return;
        }

        try {
            const seen =
                localStorage.getItem(
                    guideStorageKey
                );
            if (seen !== "true") {
                setShowTailorGuide(true);
            }
        } catch {
            setShowTailorGuide(true);
        }
    }, [
        hasInitialRenderFinished,
        generating,
        compiling,
        showTailoringPanel,
        guideStorageKey
    ]);

    useEffect(() => {
        if (!showTailorGuide) {
            return;
        }

        const updateRect = () => {
            if (!tailorButtonRef.current) {
                return;
            }
            const rect =
                tailorButtonRef.current.getBoundingClientRect();
            setTailorBtnRect({
                top: rect.top,
                left: rect.left,
                width: rect.width,
                height: rect.height
            });
        };

        const handleKeyDown = (e) => {
            if (e.key === "Escape") {
                dismissTailorGuide();
            }
        };

        updateRect();
        window.addEventListener("resize", updateRect);
        window.addEventListener("scroll", updateRect, true);
        window.addEventListener("keydown", handleKeyDown);

        return () => {
            window.removeEventListener("resize", updateRect);
            window.removeEventListener("scroll", updateRect, true);
            window.removeEventListener("keydown", handleKeyDown);
        };
    }, [
        showTailorGuide,
        leftWidth,
        dismissTailorGuide
    ]);

    // =========================
    // CLEAN PDF URL
    // =========================

    useEffect(() => {
        return () => {
            if (pdfUrl) {
                URL.revokeObjectURL(
                    pdfUrl
                );
            }
        };
    }, [pdfUrl]);

    // =========================
    // FIRST-TIME GUIDE GEOMETRY
    // =========================

    let guideLayout = null;
    if (showTailorGuide && tailorBtnRect && typeof window !== "undefined") {
        const cardWidth = Math.min(340, window.innerWidth - 32);
        const buttonCenterX = tailorBtnRect.left + tailorBtnRect.width / 2;
        const cardLeft = Math.min(
            Math.max(16, buttonCenterX - cardWidth / 2),
            window.innerWidth - cardWidth - 16
        );
        const cardTop = tailorBtnRect.top + tailorBtnRect.height + 16;
        const arrowLeft = Math.min(
            Math.max(20, buttonCenterX - cardLeft),
            cardWidth - 20
        );
        guideLayout = { cardWidth, cardLeft, cardTop, arrowLeft };
    }

    // =========================
    // UI
    return (
        <div className="h-screen flex flex-col bg-[conic-gradient(at_bottom_left,_var(--tw-gradient-stops))] from-indigo-50 via-white to-purple-50 font-sans">

            {/* ========================= */}
            {/* FIRST-TIME TAILOR GUIDE   */}
            {/* ========================= */}

            {showTailorGuide && tailorBtnRect && guideLayout && (
                <div
                    className="fixed inset-0 z-[90]"
                    role="dialog"
                    aria-modal="false"
                    aria-label="Tailor Resume quick start guide"
                >
                    {/* Click-to-dismiss backdrop */}
                    <div
                        className="absolute inset-0"
                        onClick={dismissTailorGuide}
                    />

                    {/* Spotlight ring around the Tailor Resume button */}
                    <button
                        type="button"
                        onClick={openTailoringPanel}
                        aria-label="Open Tailor Resume panel"
                        style={{
                            top: tailorBtnRect.top - 5,
                            left: tailorBtnRect.left - 5,
                            width: tailorBtnRect.width + 10,
                            height: tailorBtnRect.height + 10,
                            boxShadow: "0 0 0 9999px rgba(15, 23, 42, 0.42)"
                        }}
                        className="fixed z-[91] rounded-2xl border-2 border-indigo-400 bg-transparent ring-4 ring-indigo-400/35 transition-all hover:border-indigo-300 focus:outline-none"
                    />

                    {/* Directional coach card */}
                    <div
                        style={{
                            top: guideLayout.cardTop,
                            left: guideLayout.cardLeft,
                            width: guideLayout.cardWidth
                        }}
                        className="fixed z-[92] rounded-2xl border border-indigo-100 bg-white p-5 shadow-2xl shadow-slate-900/25"
                    >
                        {/* Upward arrow pointing at Tailor Resume button */}
                        <div
                            style={{ left: guideLayout.arrowLeft - 8 }}
                            className="absolute -top-2 h-4 w-4 rotate-45 border-l border-t border-indigo-100 bg-white"
                            aria-hidden="true"
                        />

                        <div className="relative z-10">
                            <span className="inline-flex items-center rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-indigo-700 border border-indigo-100">
                                Quick Start
                            </span>

                            <h3 className="mt-2.5 text-base font-bold text-slate-900">
                                Tailor your resume to any job
                            </h3>

                            <p className="mt-1.5 text-xs leading-5 text-slate-600">
                                Click <span className="font-semibold text-indigo-700">&ldquo;Tailor Resume&rdquo;</span> to paste a job description, pick sections and project count, and let AI customize your master resume.
                            </p>

                            <div className="mt-4 flex items-center justify-end gap-2">
                                <button
                                    type="button"
                                    onClick={dismissTailorGuide}
                                    className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900"
                                >
                                    Got it
                                </button>

                                <button
                                    type="button"
                                    onClick={openTailoringPanel}
                                    className="rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition-all hover:from-indigo-500 hover:to-purple-500 active:scale-95"
                                >
                                    Tailor Resume &rarr;
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* ========================= */}
            {/* TAILORING PANEL           */}
            {/* ========================= */}

            {showTailoringPanel && (
                <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4 animate-fade-in">

                    <div className="w-full max-w-3xl max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-2xl border border-white/20 animate-slide-up">

                        {/* Header */}
                        <div className="flex items-center justify-between border-b border-slate-100 px-8 py-6 bg-gradient-to-r from-slate-50 to-white sticky top-0 z-10">

                            <div>
                                <h2 className="text-2xl font-bold font-display text-slate-900">
                                    Tailor Resume
                                </h2>

                                <p className="mt-1 text-sm text-slate-500">
                                    Generate a resume specifically
                                    for this job description.
                                </p>
                            </div>

                            <button
                                onClick={() =>
                                    setShowTailoringPanel(
                                        false
                                    )
                                }
                                disabled={
                                    generating
                                }
                                className="w-8 h-8 flex items-center justify-center rounded-full bg-slate-100 text-slate-500 hover:bg-slate-200 hover:text-slate-900 transition-colors"
                            >
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                            </button>

                        </div>

                        <div className="space-y-8 p-8">

                            {/* In-modal loading state */}
                            {generating ? (
                                <TailoringLoader />
                            ) : (<>

                            <div>
                                <label className="mb-2 block text-sm font-semibold text-slate-700">
                                    Job Description
                                </label>

                                <textarea
                                    value={
                                        jobDescription
                                    }
                                    onChange={(e) =>
                                        setJobDescription(
                                            e.target
                                                .value
                                        )
                                    }
                                    placeholder="Paste the job description here..."
                                    rows={10}
                                    disabled={
                                        generating
                                    }
                                    className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm outline-none transition-all focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 focus:bg-white"
                                />
                            </div>

                            {/* ========================= */}
                            {/* PROJECT LIMIT              */}
                            {/* ========================= */}

                            <div>
                                <label className="mb-2 block text-sm font-semibold text-slate-700">
                                    Maximum Projects
                                </label>

                                <input
                                    type="number"
                                    min="1"
                                    max="10"
                                    value={
                                        projectLimit
                                    }
                                    onChange={(e) =>
                                        setProjectLimit(
                                            e.target
                                                .value
                                        )
                                    }
                                    disabled={
                                        generating
                                    }
                                    className="w-32 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2 text-sm outline-none transition-all focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 focus:bg-white"
                                />

                                <p className="mt-1 text-xs text-gray-500">
                                    Leave empty if you don't
                                    want to enforce a project limit.
                                </p>
                            </div>

                            {/* ========================= */}
                            {/* SECTIONS                   */}
                            {/* ========================= */}

                            <div>
                                <label className="mb-3 block text-sm font-semibold text-slate-700">
                                    Sections to Include
                                </label>

                                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">

                                    {Object.entries(
                                        sections
                                    ).map(
                                        ([
                                            section,
                                            enabled
                                        ]) => (
                                            <label
                                                key={
                                                    section
                                                }
                                                className={`flex cursor-pointer items-center gap-3 rounded-xl border px-4 py-3 transition-colors ${enabled ? "border-indigo-500 bg-indigo-50" : "border-slate-200 hover:bg-slate-50"}`}
                                            >
                                                <input
                                                    type="checkbox"
                                                    checked={
                                                        enabled
                                                    }
                                                    onChange={() =>
                                                        toggleSection(
                                                            section
                                                        )
                                                    }
                                                    disabled={
                                                        generating
                                                    }
                                                    className="h-4 w-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500"
                                                />

                                                <span className={`text-sm capitalize font-medium ${enabled ? "text-indigo-900" : "text-slate-700"}`}>
                                                    {
                                                        section
                                                    }
                                                </span>
                                            </label>
                                        )
                                    )}

                                </div>
                            </div>

                            {/* ========================= */}
                            {/* INSTRUCTIONS               */}
                            {/* ========================= */}

                            <div>
                                <label className="mb-2 block text-sm font-semibold text-slate-700">
                                    Additional Instructions
                                </label>

                                <textarea
                                    value={
                                        instructions
                                    }
                                    onChange={(e) =>
                                        setInstructions(
                                            e.target
                                                .value
                                        )
                                    }
                                    placeholder={
                                        "One instruction per line.\nExample: Use 4 key points per project.\nExample: Include all 3 projects and emphasize backend development."
                                    }
                                    rows={5}
                                    disabled={
                                        generating
                                    }
                                    className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm outline-none transition-all focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 focus:bg-white"
                                />

                                <p className="mt-1 text-xs text-gray-500">
                                    Custom instructions take top priority over
                                    section toggles, project limits, and defaults
                                    (default: 3 key points per project).
                                </p>
                            </div>

                            </>)}

                        </div>

                        {/* Footer */}
                        <div className="flex justify-end gap-3 border-t border-slate-100 bg-slate-50 px-8 py-6 rounded-b-2xl sticky bottom-0">

                            <button
                                onClick={() =>
                                    setShowTailoringPanel(
                                        false
                                    )
                                }
                                disabled={
                                    generating
                                }
                                className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50 transition-colors shadow-sm active:scale-95">
                                Cancel
                            </button>

                            <button
                                onClick={
                                    tailorResume
                                }
                                disabled={
                                    generating ||
                                    !jobDescription.trim()
                                }
                                className="rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 px-6 py-2.5 text-sm font-semibold text-white transition-all hover:from-indigo-500 hover:to-purple-500 disabled:cursor-not-allowed disabled:opacity-50 shadow-md active:scale-95 flex items-center gap-2"
                            >
                                {generating ? (
                                    <>
                                        <svg className="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                                        Tailoring...
                                    </>
                                ) : (
                                    <>
                                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"></path></svg>
                                        Generate Tailored Resume
                                    </>
                                )}
                            </button>

                        </div>

                    </div>

                </div>
            )}

            {/* ========================= */}
            {/* MAIN CONTENT              */}
            {/* ========================= */}

            <main className="flex-1 min-h-0 p-4 md:p-6 pb-6 pt-4">

                <div
                    ref={containerRef}
                    className={`h-full min-h-0 flex gap-4 ${isResizing
                        ? "select-none"
                        : ""
                        }`}
                >

                    {/* ========================= */}
                    {/* LATEX EDITOR              */}
                    {/* ========================= */}

                    <section
                        style={{
                            width: `${leftWidth}%`
                        }}
                        className="min-w-[20%] min-h-0 bg-white/70 backdrop-blur-md rounded-2xl border border-white/40 shadow-xl overflow-hidden flex flex-col"
                    >

                        {/* Toolbar */}
                        <div className="h-16 shrink-0 flex items-center justify-between px-6 bg-white/50 border-b border-slate-200/60 backdrop-blur-sm">

                            <div className="flex items-center gap-4">

                                <button
                                    onClick={() =>
                                        navigate(
                                            "/templates"
                                        )
                                    }
                                    className="text-sm font-medium text-slate-500 hover:text-indigo-600 transition-colors flex items-center gap-1"
                                >
                                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 19l-7-7 7-7"></path></svg>
                                    Templates
                                </button>

                                <div className="h-6 w-px bg-slate-300" />

                                <span className="text-sm font-bold font-display text-slate-800 bg-slate-100 px-3 py-1 rounded-full">
                                    {templateName}
                                </span>

                            </div>

                            <div className="flex items-center gap-3">

                                <button
                                    ref={tailorButtonRef}
                                    onClick={openTailoringPanel}
                                    disabled={
                                        generating ||
                                        compiling
                                    }
                                    className={`rounded-xl bg-indigo-50 border border-indigo-100 px-4 py-2 text-sm font-semibold text-indigo-700 hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-50 transition-all shadow-sm flex items-center gap-2 ${showTailorGuide ? "ring-4 ring-indigo-400/40" : ""}`}
                                >
                                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"></path></svg>
                                    Tailor Resume
                                </button>

                                <button
                                    onClick={() =>
                                        compileLatex(
                                            latex
                                        )
                                    }
                                    disabled={
                                        compiling ||
                                        generating ||
                                        !latex
                                    }
                                    className="rounded-xl bg-gray-900 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-600 disabled:cursor-not-allowed disabled:opacity-50 transition-colors shadow-md flex items-center gap-2"
                                >
                                    {compiling ? (
                                        <>
                                            <svg className="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                                            Compiling...
                                        </>
                                    ) : (
                                        <>
                                            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"></path><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                                            Compile
                                        </>
                                    )}
                                </button>

                            </div>

                        </div>

                        {/* Monaco */}
                        <div className="flex-1 min-h-0">
                            <LatexEditor
                                value={latex}
                                onChange={
                                    setLatex
                                }
                            />
                        </div>

                    </section>

                    {/* ========================= */}
                    {/* DRAG HANDLE               */}
                    {/* ========================= */}

                    <div
                        onMouseDown={
                            startResizing
                        }
                        className="w-4 flex items-center justify-center cursor-col-resize hover:bg-indigo-100/50 active:bg-indigo-100 transition-colors flex-shrink-0 group/resize rounded-lg"
                    >
                        <div className="w-1 h-12 bg-slate-300 rounded-full group-hover/resize:bg-indigo-400 transition-colors"></div>
                    </div>

                    {/* ========================= */}
                    {/* PDF PREVIEW               */}
                    {/* ========================= */}

                    <section
                        style={{
                            width: `${100 -
                                leftWidth
                                }%`
                        }}
                        className="min-w-[20%] min-h-0 bg-white/70 backdrop-blur-md rounded-2xl border border-white/40 shadow-xl overflow-hidden flex flex-col relative"
                    >

                        {isResizing && (
                            <div className="absolute inset-0 z-50 cursor-col-resize bg-transparent" />
                        )}

                        {/* Preview Toolbar */}
                        <div className="h-16 shrink-0 flex items-center justify-between px-6 bg-white/50 border-b border-slate-200/60 backdrop-blur-sm">

                            <span className="text-sm font-bold font-display text-slate-800">
                                Live Preview
                            </span>

                            {pdfUrl && (
                                <a
                                    href={pdfUrl}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="text-sm font-semibold text-indigo-600 hover:text-indigo-800 hover:bg-indigo-50 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5"
                                >
                                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"></path></svg>
                                    Open PDF
                                </a>
                            )}

                        </div>

                        {/* PDF */}
                        <div className="flex-1 min-h-0 overflow-hidden bg-slate-100/50">
                            <PdfPreview
                                pdfUrl={
                                    pdfUrl
                                }
                                isLoading={
                                    generating || compiling
                                }
                            />
                        </div>

                    </section>

                </div>

            </main>

        </div>
    );
};

export default ResumeStudio;