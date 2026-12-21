import { useState } from "react";
import {
    BrowserRouter,
    Navigate,
    Route,
    Routes
} from "react-router-dom";

import { AuthProvider, useAuth } from "./context/AuthContext";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import Profile from "./pages/Profile";
import MasterResume from "./pages/MasterResume";
import ResumeStudio from "./pages/ResumeStudio";
import TemplateSelection from "./pages/TemplateSelection";

const ProtectedRoute = ({ children }) => {
    const { user, loading } = useAuth();

    if (loading) {
        return (
            <div className="min-h-screen flex flex-col items-center justify-center bg-[#F5F7FF] text-slate-800 gap-4">
                <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-200 border-t-indigo-600" />
                <div className="text-center">
                    <p className="text-lg font-extrabold tracking-tight">
                        Tailor<span className="text-indigo-600">-R</span>
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                        Preparing your workspace...
                    </p>
                </div>
            </div>
        );
    }

    if (!user) {
        return <Navigate to="/login" replace />;
    }

    return children;
};

const ServerWarmupBanner = () => {
    const { serverWaking } = useAuth();
    const [dismissed, setDismissed] = useState(false);

    if (!serverWaking || dismissed) {
        return null;
    }

    return (
        <div
            role="status"
            aria-live="polite"
            className="fixed bottom-4 right-4 z-50 flex items-center gap-2.5 rounded-full border border-indigo-200/80 bg-white/95 px-4 py-2.5 text-xs font-medium text-slate-700 shadow-lg shadow-indigo-950/10 backdrop-blur-md"
        >
            <span className="relative flex h-2.5 w-2.5 shrink-0">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-indigo-400 opacity-75" />
                <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-indigo-600" />
            </span>
            <span>Waking up server&hellip; you can keep browsing.</span>
            <button
                type="button"
                onClick={() => setDismissed(true)}
                aria-label="Dismiss server wake-up notification"
                className="ml-1 rounded-full p-0.5 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700"
            >
                <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M18 6 6 18M6 6l12 12" />
                </svg>
            </button>
        </div>
    );
};

function AppRoutes() {
    return (
        <>
            <Routes>
                <Route
                    path="/"
                    element={<Navigate to="/dashboard" replace />}
                />

                <Route
                    path="/login"
                    element={<Login />}
                />

                <Route
                    path="/register"
                    element={<Register />}
                />

                <Route
                    path="/dashboard"
                    element={
                        <ProtectedRoute>
                            <Dashboard />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/profile"
                    element={
                        <ProtectedRoute>
                            <Profile />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/masterresume"
                    element={
                        <ProtectedRoute>
                            <MasterResume />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/templates"
                    element={<TemplateSelection />}
                />

                <Route
                    path="/studio"
                    element={<ResumeStudio />}
                />
            </Routes>
            <ServerWarmupBanner />
        </>
    );
}

function App() {
    return (
        <AuthProvider>
            <BrowserRouter>
                <AppRoutes />
            </BrowserRouter>
        </AuthProvider>
    );
}

export default App;