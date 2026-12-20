const Resume = require("../models/Resume");

const {
    renderTemplate
} = require("./templateRenderer");

const generateLatex = async (
    userId,
    templateId,
    tailoredResume = null
) => {
    const resume =
        await Resume.findOne({
            userId
        });

    if (!resume) {
        throw new Error(
            "Resume not found"
        );
    }

    console.log("tailored REsume :   ");
    console.log(tailoredResume);

    const latex =
        await renderTemplate(
            templateId,
            resume,
            tailoredResume
        );
    
    console.log("latex : ")
    console.log(latex);
    return latex;
};

module.exports = {
    generateLatex
};