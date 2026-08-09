# SkillSync — AI Resume Analyzer & Job Role Recommender

A full-stack web app that analyzes a resume and tells you:
- which job roles it best matches, with a numeric match score
- which of your skills were detected, grouped by category
- exactly which skills you're missing for your top-matched role
- an ATS (Applicant Tracking System) readability score with a full breakdown

Everything runs **locally** — there's no external AI API and no API key required.
All the "AI" is real, explainable NLP/ML: TF-IDF vectorization, cosine similarity,
and a rule-based scoring system, all visible and readable in `utils/analyzer.py`.

## Tech stack

| Layer     | Tech |
|-----------|------|
| Backend   | Python, Flask, REST API |
| ML/NLP    | scikit-learn (TF-IDF + cosine similarity), custom skill-extraction engine |
| File parsing | PyPDF2 (resume upload as PDF or plain text) |
| Frontend  | HTML, CSS, vanilla JavaScript (no framework, no build step) |

## Project structure

```
skillsync/
├── app.py                    # Flask app: serves the frontend + REST API
├── requirements.txt
├── utils/
│   └── analyzer.py           # Core NLP/ML logic: skill extraction, matching, ATS scoring
├── data/
│   ├── job_roles.json        # 12 job roles with required/nice-to-have skills
│   └── skills_master.json    # ~90-skill taxonomy across 9 categories
├── static/
│   ├── index.html            # Dashboard: Analyze / Explore Roles / Analytics / How it Works
│   ├── css/style.css
│   └── js/script.js
└── sample_resumes/
    └── sample_data_analyst.txt   # Paste this in for a quick demo
```

## Setup

```bash
cd skillsync
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## API endpoints

| Method | Route          | Description |
|--------|----------------|--------------|
| GET    | `/api/roles`   | Returns the full job role dataset |
| GET    | `/api/skills`  | Returns the skills taxonomy |
| POST   | `/api/analyze` | Accepts `{ "resume_text": "..." }` JSON or a `resume_file` upload (.txt/.pdf); returns full analysis |
| GET    | `/api/health`  | Health check |

## How the matching works

1. **Skill extraction** — the resume text is scanned against a ~90-skill taxonomy using
   boundary-aware regex, so short skill names don't false-match inside longer words.
2. **Role matching** — each job role's description plus its required/nice-to-have skills
   (required skills weighted 3x) is turned into a TF-IDF vector alongside the resume.
   Cosine similarity between the resume vector and each role vector produces a ranked
   match score from 0–100%.
3. **Skill gap** — the required skills of the top-matched role that weren't found in the
   resume are surfaced directly.
4. **ATS score** — a transparent, rule-based score (0–100) built from resume length,
   section structure (Education / Experience / Skills / Projects / Certifications),
   keyword density, bullet-point usage, and presence of quantified achievements.

## Talking points for interviews

- **Why TF-IDF + cosine similarity instead of calling an LLM API?** It's fast, fully
  explainable, deterministic, and has zero external dependency or cost — every score
  can be traced back to exactly which words drove it.
- **Extending it**: swapping in sentence embeddings (e.g. `sentence-transformers`) for
  the vectorization step would be a natural v2, trading some interpretability for
  better semantic matching.
- **Data**: the role/skill datasets are just JSON, so this is easy to extend to more
  roles or scope to a specific industry.

## Ideas for extending this further

- Persist analyses to a database (SQLite) and show history over time
- Add authentication so users can save multiple resume versions
- Swap TF-IDF for sentence embeddings for better semantic (not just keyword) matching
- Deploy the Flask backend + a small frontend build to Render/Railway for a live demo link
