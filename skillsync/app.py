"""
SkillSync — AI Resume Analyzer & Job Role Recommender
Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

import os
from flask import Flask, request, jsonify, send_from_directory

from utils.analyzer import analyze_resume, JOB_ROLES, SKILLS_MASTER

try:
    from PyPDF2 import PdfReader
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="")


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/roles", methods=["GET"])
def get_roles():
    return jsonify(JOB_ROLES)


@app.route("/api/skills", methods=["GET"])
def get_skills():
    return jsonify(SKILLS_MASTER)


@app.route("/api/analyze", methods=["POST"])
def analyze():
    resume_text = ""

    if "resume_file" in request.files and request.files["resume_file"].filename:
        uploaded = request.files["resume_file"]
        filename = uploaded.filename.lower()
        if filename.endswith(".pdf"):
            if not PDF_SUPPORT:
                return jsonify({
                    "error": "PDF support isn't installed. Run: pip install PyPDF2"
                }), 500
            reader = PdfReader(uploaded)
            resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            resume_text = uploaded.read().decode("utf-8", errors="ignore")
    else:
        data = request.get_json(silent=True) or {}
        resume_text = data.get("resume_text", "")

    resume_text = resume_text.strip()
    if len(resume_text) < 30:
        return jsonify({"error": "Please provide more resume text (at least a few sentences)."}), 400

    result = analyze_resume(resume_text)
    return jsonify(result)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
