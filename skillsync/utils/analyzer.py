"""
SkillSync analysis engine.

Uses classic, explainable NLP/ML techniques (no external API calls, everything
runs locally):
  - keyword-based skill extraction against a curated skills taxonomy
  - TF-IDF vectorization + cosine similarity for resume <-> job role matching
  - a rule-based ATS (Applicant Tracking System) readability score
"""

import json
import os
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

with open(os.path.join(DATA_DIR, "job_roles.json"), encoding="utf-8") as f:
    JOB_ROLES = json.load(f)

with open(os.path.join(DATA_DIR, "skills_master.json"), encoding="utf-8") as f:
    SKILLS_MASTER = json.load(f)  # {"Programming Languages": [...], ...}

FLAT_SKILLS = []
SKILL_TO_CATEGORY = {}
for category, skills in SKILLS_MASTER.items():
    for s in skills:
        FLAT_SKILLS.append(s)
        SKILL_TO_CATEGORY[s.lower()] = category

# Longest-first so multi-word skills (e.g. "Machine Learning") are matched
# before shorter substrings could interfere.
FLAT_SKILLS_SORTED = sorted(FLAT_SKILLS, key=len, reverse=True)


def extract_skills(text):
    """Find which known skills appear in a block of free text."""
    text_l = " " + re.sub(r"[^a-z0-9\+\#\.\s]", " ", text.lower()) + " "
    found = []
    for skill in FLAT_SKILLS_SORTED:
        escaped = re.escape(skill.lower())
        # allow a trailing plural "s" (e.g. "REST APIs" should still match "REST API")
        pattern = r"(?<![a-z0-9])" + escaped + r"s?(?![a-z0-9])"
        if re.search(pattern, text_l):
            found.append(skill)

    seen, unique = set(), []
    for s in found:
        if s.lower() not in seen:
            seen.add(s.lower())
            unique.append(s)
    return unique


def _role_corpus_text(role):
    # Repeat required skills to weight them more heavily in the TF-IDF space.
    weighted = " ".join(role["required_skills"] * 3 + role.get("nice_to_have", []) * 2)
    return f'{role["title"]} {role["description"]} {weighted}'


def match_roles(resume_text, top_n=5):
    """Rank job roles by cosine similarity between the resume and each role profile."""
    corpus = [resume_text] + [_role_corpus_text(r) for r in JOB_ROLES]
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf = vectorizer.fit_transform(corpus)
    sims = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()

    results = []
    for role, score in zip(JOB_ROLES, sims):
        results.append({
            "id": role["id"],
            "title": role["title"],
            "category": role["category"],
            "match_score": round(float(score) * 100, 1),
            "required_skills": role["required_skills"],
        })
    results.sort(key=lambda r: r["match_score"], reverse=True)
    return results[:top_n]


def skill_gap(found_skills, role_id):
    role = next((r for r in JOB_ROLES if r["id"] == role_id), None)
    if not role:
        return []
    found_l = {s.lower() for s in found_skills}
    return [s for s in role["required_skills"] if s.lower() not in found_l]


SECTION_KEYWORDS = {
    "Education": ["education", "academic background", "qualification"],
    "Experience": ["experience", "work history", "internship", "employment"],
    "Skills": ["skills", "technical skills", "core competencies"],
    "Projects": ["projects", "personal projects", "academic projects"],
    "Certifications": ["certification", "certificate", "courses"],
}


def detect_sections(text):
    text_l = text.lower()
    return {section: any(k in text_l for k in kws) for section, kws in SECTION_KEYWORDS.items()}


def compute_ats_score(text, found_skills):
    """A transparent, rule-based approximation of an ATS readability score."""
    breakdown = {}

    word_count = len(text.split())
    if 250 <= word_count <= 900:
        pts = 20
    elif 150 <= word_count < 250 or 900 < word_count <= 1200:
        pts = 12
    else:
        pts = 5
    breakdown["Length"] = pts

    sections = detect_sections(text)
    breakdown["Structure (sections found)"] = sum(1 for v in sections.values() if v) * 6

    breakdown["Keyword / skill density"] = min(len(found_skills) * 3, 30)

    bullet_lines = len(re.findall(r"(^|\n)\s*[-\u2022\*]\s+", text))
    breakdown["Bullet point usage"] = min(bullet_lines * 2, 14)

    has_metrics = len(re.findall(r"\b\d+%|\b\d+\+|\$\d+|\b\d{2,}\b", text)) > 0
    breakdown["Quantified achievements"] = 10 if has_metrics else 0

    total = min(sum(breakdown.values()), 100)
    return total, breakdown, sections


def analyze_resume(text):
    found_skills = extract_skills(text)
    matches = match_roles(text, top_n=5)
    top_role = matches[0] if matches else None
    missing = skill_gap(found_skills, top_role["id"]) if top_role else []
    ats_score, ats_breakdown, sections = compute_ats_score(text, found_skills)

    skills_by_category = {}
    for s in found_skills:
        cat = SKILL_TO_CATEGORY.get(s.lower(), "Other")
        skills_by_category.setdefault(cat, []).append(s)

    return {
        "word_count": len(text.split()),
        "found_skills": found_skills,
        "skills_by_category": skills_by_category,
        "role_matches": matches,
        "top_match": top_role,
        "missing_skills_for_top_match": missing,
        "ats_score": ats_score,
        "ats_breakdown": ats_breakdown,
        "sections_detected": sections,
    }
