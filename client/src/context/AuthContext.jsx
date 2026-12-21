
import {
    createContext,
    useContext,
    useEffect,
    useState
} from "react";

import api from "../services/api";

const AuthContext = createContext();

const TOKEN_KEY = "token";
const USER_KEY = "user";

const parseJwtPayload = (token) => {
    try {
        const parts = token.split(".");
        if (parts.length !== 3) {
            return null;
        }
        const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
        const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
        return JSON.parse(atob(padded));
    } catch {
        return null;
    }
};

const isTokenExpired = (payload) =>
    typeof payload?.exp === "number" && payload.exp * 1000 <= Date.now();

const readCachedUser = () => {
    try {
        const raw = localStorage.getItem(USER_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch {
        return null;
    }
};

const saveCachedUser = (userData) => {
    try {
        if (userData) {
            localStorage.setItem(USER_KEY, JSON.stringify(userData));
        } else {
            localStorage.removeItem(USER_KEY);
        }
    } catch {
        // Ignore storage errors in restricted environments
    }
};

const clearAuthStorage = () => {
    try {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
    } catch {
        // Ignore storage errors in restricted environments
    }
};

const getInitialAuthState = () => {
    try {
        const token = localStorage.getItem(TOKEN_KEY);
        if (!token) {
            return { user: null, hasToken: false };
        }

        const payload = parseJwtPayload(token);
        if (isTokenExpired(payload)) {
            clearAuthStorage();
            return { user: null, hasToken: false };
        }

        const cachedUser = readCachedUser();
        return {
            user: cachedUser || { id: payload?.id || null },
            hasToken: true
        };
    } catch {
        return { user: null, hasToken: false };
    }
};

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(() => getInitialAuthState().user);
    const [loading] = useState(false);
    const [serverWaking, setServerWaking] = useState(false);

    const login = async (email, password) => {
        const response = await api.post("/auth/login", {
            email,
            password
        });

        try {
            localStorage.setItem(TOKEN_KEY, response.data.token);
        } catch {
            // Ignore storage errors in restricted environments
        }
        saveCachedUser(response.data.user);
        setUser(response.data.user);
        setServerWaking(false);
    };

    const register = async (name, email, password) => {
        const response = await api.post("/auth/register", {
            name,
            email,
            password
        });

        try {
            localStorage.setItem(TOKEN_KEY, response.data.token);
        } catch {
            // Ignore storage errors in restricted environments
        }
        saveCachedUser(response.data.user);
        setUser(response.data.user);
        setServerWaking(false);
    };

    const updateUser = async (profileData) => {
        const response = await api.patch(
            "/auth/me",
            profileData
        );

        saveCachedUser(response.data.user);
        setUser(response.data.user);

        return response.data.user;
    };

    const logout = () => {
        clearAuthStorage();
        setUser(null);
    };

    useEffect(() => {
        let isMounted = true;
        const { hasToken } = getInitialAuthState();

        // Only show the warm-up pill if the backend takes >2.5s to respond.
        const wakeTimer = setTimeout(() => {
            if (isMounted) {
                setServerWaking(true);
            }
        }, 2500);

        const syncSessionAndWarmUp = async () => {
            try {
                if (hasToken) {
                    const response = await api.get("/auth/me");
                    if (isMounted) {
                        setUser(response.data.user);
                        saveCachedUser(response.data.user);
                    }
                    // Also trigger non-blocking AI service warm-up.
                    api.get("/health").catch(() => {});
                } else {
                    await api.get("/health").catch(() => {});
                }
            } catch (error) {
                const status = error?.response?.status;
                // Only clear auth on genuine unauthorized responses; keep cached
                // session during Render cold-start timeouts or 5xx errors.
                if (status === 401 || status === 403) {
                    clearAuthStorage();
                    if (isMounted) {
                        setUser(null);
                    }
                }
            } finally {
                clearTimeout(wakeTimer);
                if (isMounted) {
                    setServerWaking(false);
                }
            }
        };

        syncSessionAndWarmUp();

        return () => {
            isMounted = false;
            clearTimeout(wakeTimer);
        };
    }, []);

    return (
        <AuthContext.Provider
            value={{
                user,
                loading,
                serverWaking,
                login,
                register,
                logout,
                updateUser
            }}
        >
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext);