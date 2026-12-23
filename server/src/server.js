const express = require("express");
const cors = require("cors");
const dotenv = require("dotenv");
const axios = require("axios");

const connectDB = require("./config/db");

const authRoutes = require("./routes/authRoutes");
const resumeRoutes = require("./routes/resumeRoutes");
const renderRoutes = require("./routes/renderRoutes");
const tailoringRoutes = require("./routes/tailoringRoutes");


dotenv.config({ quiet: true });

connectDB();


const app = express();


const allowedOrigins = [
    process.env.CLIENT_URL,
    "http://localhost:5173"
].filter(Boolean);

app.use(
    cors({
        origin: (origin, callback) => {
            if (!origin || allowedOrigins.includes(origin)) {
                callback(null, true);
            } else {
                callback(new Error("Not allowed by CORS"));
            }
        },
        credentials: true
    })
);


app.use(express.json());


app.use((req, res, next) => {
    // Skip root keep-alive pings from cron-job.org to keep logs clean.
    if (req.path === "/") {
        return next();
    }

    const startedAt = Date.now();
    res.on("finish", () => {
        console.log(
            `[http] ${req.method} ${req.originalUrl} ${res.statusCode} ${Date.now() - startedAt}ms`
        );
    });

    next();
});


app.get("/", (req, res) => {
    res.json({
        message:
            "Resume Builder API is running"
    });
});


app.get("/api/health", (req, res) => {
    const aiServiceUrl =
        process.env.AI_SERVICE_URL || "http://localhost:8001";

    // Fire-and-forget warm-up so both Render services boot in parallel.
    axios
        .get(`${aiServiceUrl}/health`, { timeout: 60000 })
        .catch(() => {});

    res.json({ status: "ok" });
});


app.use(
    "/api/auth",
    authRoutes
);


app.use(
    "/api/resume",
    resumeRoutes
);


app.use(
    "/api/render",
    renderRoutes
);


app.use(
    "/api/tailoring",
    tailoringRoutes
);


const PORT =
    process.env.PORT || 5000;


app.listen(
    PORT,
    () => {
        console.log(
            `Server running on port ${PORT}`
        );
    }
);