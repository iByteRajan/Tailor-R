import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

const templates = [
    {
        id: "modern",
        name: "Modern Professional",
        description: "A clean, balanced single-column layout with crisp dividers and easy-to-scan sections.",
        color: "from-blue-500 to-cyan-400",
        preview: "/previews/modern.png"
    },
    {
        id: "classic",
        name: "Executive Classic",
        description: "A traditional uppercase-section layout favored for enterprise, finance, and engineering roles.",
        color: "from-slate-700 to-slate-900",
        preview: "/previews/classic.png"
    },
    {
        id: "creative",
        name: "Creative Studio",
        description: "A vibrant magenta-accented layout that gives headings and links a bold, standout identity.",
        color: "from-pink-500 to-orange-400",
        preview: "/previews/creative.png"
    },
    {
        id: "alta",
        name: "Alta",
        description: "A sharp two-column layout pairing experience and projects on the left with education and skills on the right.",
        color: "from-teal-600 to-cyan-500",
        preview: "/previews/alta.png"
    },
    {
        id: "emerald executive",
        name: "Emerald Executive",
        description: "A refined forest-green single-column format with crisp typography and subtle section rules.",
        color: "from-emerald-700 to-teal-600",
        preview: "/previews/emerald-executive.png"
    },
    {
        id: "awesome",
        name: "Awesome",
        description: "A polished academic-meets-industry design with steel-blue headings and structured spacing.",
        color: "from-sky-700 to-indigo-500",
        preview: "/previews/awesome.png"
    },
    {
        id: "professional",
        name: "Professional",
        description: "A compact, navy-accented executive layout optimized for fitting rich technical experience on one page.",
        color: "from-blue-900 to-indigo-600",
        preview: "/previews/professional.png"
    },
    {
        id: "midnight minimal",
        name: "Midnight Minimal",
        description: "A sleek minimalist layout featuring crisp navy-and-blue hierarchy with generous readability.",
        color: "from-slate-800 to-blue-600",
        preview: "/previews/midnight-minimal.png"
    },
    {
        id: "midnight sidebar",
        name: "Midnight Sidebar",
        description: "A modern two-column design with a deep navy sidebar for contact, skills, coding profiles, and certifications.",
        color: "from-indigo-950 to-blue-500",
        preview: "/previews/midnight-sidebar.png"
    }
];

const TemplateSelection = () => {
    const navigate = useNavigate();
    const [previewTemplate, setPreviewTemplate] = useState(null);

    const selectTemplate = (templateId) => {
        navigate(`/studio?template=${encodeURIComponent(templateId)}`);
    };

    useEffect(() => {
        if (!previewTemplate) {
            return;
        }

        const handleKeyDown = (event) => {
            if (event.key === "Escape") {
                setPreviewTemplate(null);
            }
        };

        window.addEventListener("keydown", handleKeyDown);
        return () => window.removeEventListener("keydown", handleKeyDown);
    }, [previewTemplate]);

    return (
        <div className="min-h-screen bg-[conic-gradient(at_top_right,_var(--tw-gradient-stops))] from-indigo-50 via-white to-purple-50 px-6 py-12 md:px-12 font-sans relative overflow-hidden">
            {/* Background Decorations */}
            <div className="absolute top-[-10%] right-[-10%] w-[50%] h-[50%] rounded-full bg-purple-200/40 blur-[120px] mix-blend-multiply pointer-events-none"></div>
            <div className="absolute bottom-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-200/40 blur-[120px] mix-blend-multiply pointer-events-none"></div>

            <div className="mx-auto max-w-6xl relative z-10">
                {/* Navigation */}
                <button
                    onClick={() => navigate("/dashboard")}
                    className="mb-10 flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-600 bg-white/60 backdrop-blur-sm rounded-full border border-gray-200 hover:bg-white hover:text-indigo-600 hover:shadow-md transition-all duration-300 w-max"
                >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"></path></svg>
                    Back to Dashboard
                </button>

                <div className="mb-12 animate-slide-up text-center">
                    <h1 className="text-4xl md:text-5xl font-extrabold font-display bg-clip-text text-transparent bg-gradient-to-r from-gray-900 to-gray-600 tracking-tight mb-4">
                        Choose your canvas
                    </h1>
                    <p className="text-lg text-gray-500 max-w-2xl mx-auto">
                        Select a template that fits your industry and style. Click any preview to inspect the full PDF layout.
                    </p>
                </div>

                <div className="grid grid-cols-1 gap-8 md:grid-cols-2 lg:grid-cols-3">
                    {templates.map((template, index) => (
                        <div
                            key={template.id}
                            className="group relative glass-panel overflow-hidden transition-all duration-500 hover:-translate-y-2 hover:shadow-2xl animate-slide-up flex flex-col"
                            style={{ animationDelay: `${index * 100}ms` }}
                        >
                            {/* Real PDF Template Preview Area */}
                            <button
                                type="button"
                                onClick={() => setPreviewTemplate(template)}
                                aria-label={`Preview ${template.name} full page`}
                                className={`relative w-full h-96 overflow-hidden bg-gradient-to-br ${template.color} p-4 flex items-center justify-center cursor-zoom-in focus:outline-none focus:ring-4 focus:ring-inset focus:ring-indigo-300`}
                            >
                                <div className="relative h-full aspect-[210/297] rounded-md bg-white shadow-2xl overflow-hidden transition-transform duration-500 group-hover:scale-[1.03]">
                                    <img
                                        src={template.preview}
                                        alt={`${template.name} resume preview`}
                                        loading="lazy"
                                        className="w-full h-full object-contain bg-white"
                                    />
                                </div>

                                {/* Hover overlay pill */}
                                <div className="pointer-events-none absolute inset-0 bg-slate-900/0 group-hover:bg-slate-900/20 transition-colors duration-300 flex items-end justify-center pb-5">
                                    <span className="inline-flex items-center gap-1.5 px-4 py-2 bg-white/95 text-slate-900 rounded-full font-semibold text-xs shadow-xl opacity-0 translate-y-3 group-hover:opacity-100 group-hover:translate-y-0 transition-all duration-300">
                                        <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-4.35-4.35M11 18a7 7 0 100-14 7 7 0 000 14zM11 8v6M8 11h6" />
                                        </svg>
                                        Preview Full Page
                                    </span>
                                </div>
                            </button>

                            <div className="p-6 bg-white/80 flex-1 flex flex-col">
                                <h2 className="text-xl font-bold font-display text-gray-900 mb-2">
                                    {template.name}
                                </h2>
                                <p className="text-sm text-gray-600 mb-6 leading-relaxed flex-1">
                                    {template.description}
                                </p>
                                <button
                                    onClick={() => selectTemplate(template.id)}
                                    className="w-full relative overflow-hidden rounded-xl bg-gray-900 px-4 py-3 text-sm font-semibold text-white shadow-lg transition-all duration-300 hover:bg-indigo-600 hover:shadow-indigo-500/30 active:scale-[0.98]"
                                >
                                    <span className="relative z-10 flex items-center justify-center gap-2">
                                        Use {template.name}
                                        <svg className="w-4 h-4 transition-transform group-hover:translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3"></path></svg>
                                    </span>
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Full-Size Preview Lightbox Modal */}
            {previewTemplate && (
                <div
                    role="dialog"
                    aria-modal="true"
                    aria-label={`${previewTemplate.name} full preview`}
                    onClick={() => setPreviewTemplate(null)}
                    className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/70 backdrop-blur-sm p-4 sm:p-6"
                >
                    <div
                        onClick={(event) => event.stopPropagation()}
                        className="relative flex flex-col w-full max-w-4xl max-h-[92vh] rounded-2xl bg-white shadow-2xl overflow-hidden border border-white/20"
                    >
                        <div className="flex items-center justify-between gap-4 border-b border-slate-100 px-6 py-4 bg-white">
                            <div className="min-w-0">
                                <h2 className="text-lg font-bold font-display text-slate-900 truncate">
                                    {previewTemplate.name}
                                </h2>
                                <p className="text-xs text-slate-500 truncate">
                                    {previewTemplate.description}
                                </p>
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                                <button
                                    type="button"
                                    onClick={() => selectTemplate(previewTemplate.id)}
                                    className="rounded-xl bg-indigo-600 px-4 py-2 text-xs sm:text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-500"
                                >
                                    Use {previewTemplate.name}
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setPreviewTemplate(null)}
                                    aria-label="Close preview"
                                    className="w-9 h-9 flex items-center justify-center rounded-full bg-slate-100 text-slate-600 hover:bg-slate-200 hover:text-slate-900 transition-colors"
                                >
                                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                                    </svg>
                                </button>
                            </div>
                        </div>

                        <div className="flex-1 overflow-y-auto bg-slate-100 p-4 sm:p-6 flex justify-center">
                            <img
                                src={previewTemplate.preview}
                                alt={`${previewTemplate.name} full page preview`}
                                className="w-full max-w-2xl h-auto rounded-lg bg-white shadow-xl border border-slate-200"
                            />
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default TemplateSelection;