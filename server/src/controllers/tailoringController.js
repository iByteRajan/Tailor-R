const Resume = require("../models/Resume");

const {
    generateTailoredResume
} = require("../services/aiClient");


const tailorResume = async (
    req,
    res
) => {

    try {

        const {
            jobDescription,
            config
        } = req.body;


        if (!jobDescription) {

            return res.status(400).json({
                message:
                    "jobDescription is required"
            });
        }


        // ==========================================
        // Find authenticated user's master resume
        // ==========================================

        const masterResume =
            await Resume.findOne({
                userId: req.user.id
            }).lean();


        if (!masterResume) {

            return res.status(404).json({
                message:
                    "Master resume not found"
            });
        }


        // ==========================================
        // Send resume + JD to Python AI service
        // ==========================================

        const startedAt = Date.now();

        const result =
            await generateTailoredResume({

                userId:
                    req.user.id,

                resumeId:
                    masterResume._id,

                jobDescription,

                masterResume,

                config:
                    config || {}
            });

        console.log(
            `[tailoring] Completed user=${req.user.id} duration=${Date.now() - startedAt}ms`
        );

        return res.json(
            result
        );

    } catch (error) {
        console.error(
            "[tailoring] Error:",
            error.response?.data?.detail || error.message
        );

        return res.status(error.response?.status || 500).json({
            message:
                error.response?.data?.detail ||
                error.message
        });
    }
};


module.exports = {
    tailorResume
};