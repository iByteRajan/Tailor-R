const PdfPreview = ({ pdfUrl, isLoading = false }) => {
    if (isLoading && !pdfUrl) {
        return (
            <div
                role="status"
                aria-live="polite"
                className="relative h-full w-full flex items-center justify-center p-6 bg-slate-100/70 overflow-hidden"
            >
                {/* A4 paper skeleton */}
                <div className="h-full max-h-[680px] aspect-[210/297] rounded-lg bg-white border border-slate-200 shadow-lg p-7 flex flex-col gap-5 animate-pulse">
                    <div className="flex flex-col items-center gap-2 border-b border-slate-100 pb-4">
                        <div className="h-5 w-2/5 rounded-md bg-slate-200" />
                        <div className="h-2.5 w-3/4 rounded bg-slate-100" />
                        <div className="h-2 w-1/2 rounded bg-slate-100" />
                    </div>

                    <div className="space-y-2">
                        <div className="h-3 w-1/4 rounded bg-slate-200" />
                        <div className="h-px w-full bg-slate-200" />
                        <div className="h-2.5 w-full rounded bg-slate-100" />
                        <div className="h-2.5 w-11/12 rounded bg-slate-100" />
                    </div>

                    <div className="space-y-2">
                        <div className="h-3 w-1/3 rounded bg-slate-200" />
                        <div className="h-px w-full bg-slate-200" />
                        <div className="flex justify-between">
                            <div className="h-2.5 w-2/5 rounded bg-slate-200" />
                            <div className="h-2.5 w-1/5 rounded bg-slate-100" />
                        </div>
                        <div className="h-2.5 w-11/12 rounded bg-slate-100" />
                        <div className="h-2.5 w-5/6 rounded bg-slate-100" />
                    </div>

                    <div className="space-y-2">
                        <div className="h-3 w-1/4 rounded bg-slate-200" />
                        <div className="h-px w-full bg-slate-200" />
                        <div className="flex justify-between">
                            <div className="h-2.5 w-1/2 rounded bg-slate-200" />
                            <div className="h-2.5 w-1/6 rounded bg-slate-100" />
                        </div>
                        <div className="h-2.5 w-full rounded bg-slate-100" />
                        <div className="h-2.5 w-4/5 rounded bg-slate-100" />
                    </div>

                    <div className="space-y-2">
                        <div className="h-3 w-1/3 rounded bg-slate-200" />
                        <div className="h-px w-full bg-slate-200" />
                        <div className="h-2.5 w-10/12 rounded bg-slate-100" />
                        <div className="h-2.5 w-3/4 rounded bg-slate-100" />
                    </div>
                </div>

                {/* Floating status pill */}
                <div className="absolute flex items-center gap-3 rounded-2xl border border-indigo-100 bg-white/95 px-5 py-3.5 shadow-xl shadow-indigo-950/10 backdrop-blur-md">
                    <div className="h-5 w-5 shrink-0 animate-spin rounded-full border-[2.5px] border-indigo-100 border-t-indigo-600" />
                    <div>
                        <p className="text-sm font-semibold text-slate-800">
                            Compiling your resume PDF&hellip;
                        </p>
                        <p className="text-xs text-slate-500">
                            This usually takes a few seconds.
                        </p>
                    </div>
                </div>
            </div>
        );
    }

    if (!pdfUrl) {
        return (
            <div className="h-full flex items-center justify-center text-gray-500">
                No preview available
            </div>
        );
    }

    return (
        <div className="relative w-full h-full">
            <iframe
                // Appending the parameters hides the browser's default PDF UI
                src={`${pdfUrl}#toolbar=0&navpanes=0&scrollbar=0`}
                title="Resume Preview"
                className="w-full h-full border-0"
            />

            {isLoading && (
                <div
                    role="status"
                    aria-live="polite"
                    className="absolute top-3 right-3 flex items-center gap-2 rounded-full border border-indigo-100 bg-white/95 px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-md backdrop-blur-md"
                >
                    <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-100 border-t-indigo-600" />
                    <span>Updating preview&hellip;</span>
                </div>
            )}
        </div>
    );
};

export default PdfPreview;