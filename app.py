"""CareerSaathi AI - Flask application. Run with: python app.py"""
import json
import logging
import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

load_dotenv()

from database.db import get_conn, init_db  # noqa: E402
from services.ai_service import ai_available, get_recommendations, get_roadmap  # noqa: E402
from services.analysis import skill_gap  # noqa: E402
from services.fallback import CAREERS  # noqa: E402
from services.validators import OPTIONS, SAMPLES, validate_profile  # noqa: E402

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=64 * 1024)
init_db()

INFO_PAGES = {
    "about": ("About CareerSaathi AI", "CareerSaathi AI helps college students explore career paths, spot skill gaps and follow a 12-week learning plan. Suggestions come from an AI model and simple rules. They are starting points for exploration, not guarantees and not a scientifically validated assessment."),
    "contact": ("Contact", "Built for a college hackathon. Questions or feedback? Reach the team at team@careersaathi.example (replace this with your team's real email before the demo)."),
    "privacy": ("Privacy", "Your answers are stored in a local database so you can come back to your progress. They are sent to the Gemini API only to generate suggestions. The API key stays on the server. Use 'Restart assessment' any time to start over."),
}


# ---------- helpers ----------
def error(message, status=400, **extra):
    return jsonify({"error": message, **extra}), status


def load_student():
    sid = session.get("student_id")
    if not sid:
        return None, None
    with get_conn() as conn:
        row = conn.execute("SELECT id, profile_json FROM students WHERE id = ?", (sid,)).fetchone()
    return (row["id"], json.loads(row["profile_json"])) if row else (None, None)


def needs_student(api=True):
    def deco(fn):
        @wraps(fn)
        def inner(*a, **kw):
            sid, profile = load_student()
            if not sid:
                return error("Please complete the assessment first.", 401) if api else redirect(url_for("assessment"))
            return fn(sid, profile, *a, **kw)
        return inner
    return deco


def create_student(profile):
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO students (name, profile_json) VALUES (?, ?)",
                           (profile["name"], json.dumps(profile)))
        session["student_id"] = cur.lastrowid
    return cur.lastrowid


def saved_recs(sid):
    with get_conn() as conn:
        row = conn.execute("SELECT data_json, source FROM recommendations WHERE student_id = ? ORDER BY id DESC LIMIT 1", (sid,)).fetchone()
    return (json.loads(row["data_json"]), row["source"]) if row else (None, None)


def store_recs(sid, recs, source):
    with get_conn() as conn:
        conn.execute("INSERT INTO recommendations (student_id, data_json, source) VALUES (?,?,?)", (sid, json.dumps(recs), source))
        conn.execute("DELETE FROM selections WHERE student_id = ?", (sid,))
        conn.execute("DELETE FROM roadmaps WHERE student_id = ?", (sid,))
        conn.execute("DELETE FROM progress WHERE student_id = ?", (sid,))


def selected_career(sid):
    with get_conn() as conn:
        row = conn.execute("SELECT career_json FROM selections WHERE student_id = ?", (sid,)).fetchone()
    return json.loads(row["career_json"]) if row else None


def career_pool(sid):
    pool = {c["title"]: c for c in CAREERS}
    recs, _ = saved_recs(sid) if sid else (None, None)
    for r in recs or []:
        if r["title"] not in pool:
            pool[r["title"]] = {**r, "simple": r["description"],
                                "learning": f"{r['difficulty']} level. Start with: " + ", ".join(r["technical_skills"][:3]) + "."}
    return pool


def roadmap_totals(weeks):
    return sum(len(w["topics"]) + len(w["exercises"]) + 1 for w in weeks)


# ---------- pages ----------
@app.route("/")
def index():
    return render_template("index.html", page="home")


@app.route("/assessment")
def assessment():
    return render_template("assessment.html", page="assessment", options=OPTIONS,
                           samples={k: v["name"] for k, v in SAMPLES.items()})


@app.route("/recommendations")
@needs_student(api=False)
def recommendations_page(sid, profile):
    return render_template("recommendations.html", page="recommendations", options=OPTIONS, name=profile["name"])


@app.route("/skills")
@needs_student(api=False)
def skills_page(sid, profile):
    return render_template("skills.html", page="skills")


@app.route("/roadmap")
@needs_student(api=False)
def roadmap_page(sid, profile):
    return render_template("roadmap.html", page="roadmap")


@app.route("/explorer")
def explorer_page():
    return render_template("explorer.html", page="explorer")


@app.route("/<name>")
def info_page(name):
    if name not in INFO_PAGES:
        return render_template("info.html", page="", title="Page not found", text="That page does not exist."), 404
    title, text = INFO_PAGES[name]
    return render_template("info.html", page=name, title=title, text=text)


@app.route("/restart", methods=["POST", "GET"])
def restart():
    session.clear()
    return redirect(url_for("assessment"))


# ---------- API ----------
@app.post("/api/assessment")
def api_assessment():
    profile, errors = validate_profile(request.get_json(silent=True))
    if errors:
        return error("Please fix the highlighted fields.", 422, details=errors)
    create_student(profile)
    return jsonify({"ok": True})


@app.post("/api/samples/<key>")
def api_sample(key):
    sample = SAMPLES.get(key)
    if not sample:
        return error("Unknown sample profile.", 404)
    profile, _ = validate_profile(sample)
    create_student(profile)
    return jsonify({"ok": True})


@app.get("/api/recommendations")
@needs_student()
def api_get_recs(sid, profile):
    recs, source = saved_recs(sid)
    return jsonify({"recommendations": recs, "source": source, "selected": (selected_career(sid) or {}).get("title")})


@app.post("/api/recommendations")
@needs_student()
def api_make_recs(sid, profile):
    """Generate recommendations. Optional overrides apply a What-If scenario to the saved profile."""
    body = request.get_json(silent=True) or {}
    overrides = body.get("overrides")
    if isinstance(overrides, dict):
        merged, errors = validate_profile({**profile, **{k: overrides[k] for k in ("areas_of_interest", "career_goals") if k in overrides}})
        if errors:
            return error("Please check the scenario inputs.", 422, details=errors)
        profile = merged
        with get_conn() as conn:
            conn.execute("UPDATE students SET profile_json = ? WHERE id = ?", (json.dumps(profile), sid))
    recs, source = get_recommendations(profile)
    store_recs(sid, recs, source)
    return jsonify({"recommendations": recs, "source": source, "selected": None})


@app.post("/api/whatif")
@needs_student()
def api_whatif(sid, profile):
    """What-If Career Simulator: preview results for changed interests/goals without saving."""
    body = request.get_json(silent=True) or {}
    merged, errors = validate_profile({**profile, "areas_of_interest": body.get("areas_of_interest"),
                                       "career_goals": body.get("career_goals") or profile["career_goals"]})
    if errors:
        return error("Pick at least one area of interest and describe your goal.", 422, details=errors)
    recs, source = get_recommendations(merged)
    return jsonify({"recommendations": recs, "source": source})


@app.post("/api/select-career")
@needs_student()
def api_select(sid, profile):
    recs, _ = saved_recs(sid)
    idx = (request.get_json(silent=True) or {}).get("index")
    if not recs or not isinstance(idx, int) or not 0 <= idx < len(recs):
        return error("Choose one of your recommendations.")
    with get_conn() as conn:
        conn.execute("INSERT OR REPLACE INTO selections (student_id, career_json) VALUES (?, ?)", (sid, json.dumps(recs[idx])))
        conn.execute("DELETE FROM roadmaps WHERE student_id = ?", (sid,))
        conn.execute("DELETE FROM progress WHERE student_id = ?", (sid,))
    return jsonify({"ok": True})


@app.get("/api/skills")
@needs_student()
def api_skills(sid, profile):
    career = selected_career(sid)
    if not career:
        return error("Choose a career first.", 409)
    return jsonify(skill_gap(profile, career))


@app.route("/api/roadmap", methods=["GET", "POST"])
@needs_student()
def api_roadmap(sid, profile):
    career = selected_career(sid)
    if not career:
        return error("Choose a career first.", 409)
    with get_conn() as conn:
        row = conn.execute("SELECT data_json, source FROM roadmaps WHERE student_id = ?", (sid,)).fetchone()
        if request.method == "GET" and not row:
            return jsonify({"weeks": None, "career": career["title"]})
        if request.method == "POST" and not row:
            weeks, source = get_roadmap(profile, career)
            conn.execute("INSERT OR REPLACE INTO roadmaps (student_id, data_json, source) VALUES (?,?,?)", (sid, json.dumps(weeks), source))
        else:
            weeks, source = json.loads(row["data_json"]), row["source"]
        done = [r["task_key"] for r in conn.execute("SELECT task_key FROM progress WHERE student_id = ? AND done = 1", (sid,))]
    return jsonify({"weeks": weeks, "source": source, "career": career["title"], "done": done, "total": roadmap_totals(weeks)})


@app.post("/api/progress")
@needs_student()
def api_progress(sid, profile):
    body = request.get_json(silent=True) or {}
    key, done = body.get("task_key"), bool(body.get("done"))
    if not isinstance(key, str) or len(key) > 20:
        return error("Invalid task.")
    with get_conn() as conn:
        row = conn.execute("SELECT data_json FROM roadmaps WHERE student_id = ?", (sid,)).fetchone()
        if not row:
            return error("Generate your roadmap first.", 409)
        weeks = json.loads(row["data_json"])
        valid = {f"w{w['week']}-t{i}" for w in weeks for i in range(len(w["topics"]))}
        valid |= {f"w{w['week']}-e{i}" for w in weeks for i in range(len(w["exercises"]))}
        valid |= {f"w{w['week']}-p" for w in weeks}
        if key not in valid:
            return error("Unknown task.")
        conn.execute("INSERT OR REPLACE INTO progress (student_id, task_key, done) VALUES (?,?,?)", (sid, key, int(done)))
        count = conn.execute("SELECT COUNT(*) FROM progress WHERE student_id = ? AND done = 1", (sid,)).fetchone()[0]
    return jsonify({"ok": True, "completed": count, "total": len(valid)})


@app.get("/api/careers")
def api_careers():
    sid, _ = load_student()
    return jsonify({"titles": list(career_pool(sid).keys())})


@app.post("/api/compare")
def api_compare():
    sid, _ = load_student()
    pool = career_pool(sid)
    titles = (request.get_json(silent=True) or {}).get("titles")
    if not isinstance(titles, list) or not 2 <= len(titles) <= 3 or any(t not in pool for t in titles):
        return error("Choose 2 or 3 careers to compare.")
    keys = ("title", "description", "simple", "technical_skills", "soft_skills", "beginner_projects",
            "difficulty", "learning", "future_opportunities")
    return jsonify({"careers": [{k: pool[t].get(k) for k in keys} for t in titles]})


@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"):
        return error("Not found.", 404)
    return render_template("info.html", page="", title="Page not found", text="That page does not exist."), 404


@app.errorhandler(500)
def server_error(_):
    if request.path.startswith("/api/"):
        return error("Something went wrong on our side. Please try again.", 500)
    return render_template("info.html", page="", title="Something went wrong", text="Please go back and try again."), 500


@app.context_processor
def inject_flags():
    return {"ai_on": ai_available()}


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1", port=int(os.getenv("PORT", 5000)))
