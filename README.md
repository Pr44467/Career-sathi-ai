# CareerSaathi AI
*Discover Your Potential. Build Your Future.*

AI career guidance for college students: assessment, 3 career matches, skill-gap analysis, 12-week roadmap, What-If simulator, readiness tracker and career comparison.
Stack: Flask, SQLite, Gemini API (server side only), Chart.js, Lucide icons.

## Run it
```bash
cd CareerSaathi-AI
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy .env.example .env
```
Edit `.env` and set `GEMINI_API_KEY` (free key: https://aistudio.google.com/apikey). Then:
```bash
python app.py                     # open http://127.0.0.1:5000
```
**No API key?** The app still works: it falls back to built-in career data and a rule-based roadmap, and labels results "Offline suggestions".

## Structure
| Path | Purpose |
|---|---|
| `app.py` | Flask routes (pages + JSON API) |
| `database/db.py` | SQLite schema (students, recommendations, selections, roadmaps, progress); DB file auto-created |
| `services/ai_service.py` | Gemini calls, JSON parsing, retry, fallback |
| `services/validators.py` | Form validation, AI output validation, sample students |
| `services/analysis.py` | Skill-gap logic |
| `services/fallback.py` | Built-in careers, offline recommendations and roadmap |
| `templates/`, `static/` | UI |

## Safety choices
API key only in `.env` (git-ignored), never sent to the browser; all input and AI output validated; AI prompts forbid guarantees and invented links (URLs are also stripped from roadmap resources); data is tied to the visitor's session and no endpoint lists students.

## Hackathon demo script (3 minutes)
1. Landing page, then **Get started**. Click a sample student (e.g. Aarav) for speed, or fill the form live.
2. Show the 3 AI career cards, then run the **What-If** simulator (change interests, apply).
3. Choose a career, show the **Skill gap** charts and priorities.
4. Open the **Roadmap**, tick a few tasks and watch readiness rise.
5. Finish in the **Explorer** comparing 3 careers. Mention the offline fallback and the **Restart** button.

## Deploy
Set `GEMINI_API_KEY` and a long random `SECRET_KEY` as environment variables, then run `gunicorn app:app` (Render, Railway, etc.). SQLite is fine for a demo; use a persistent disk if you need data to survive restarts.

## Notes
Not a validated psychometric assessment. Suggestions are ideas to explore, not guarantees of jobs or salary. Replace the placeholder email in `app.py` (`INFO_PAGES["contact"]`).
