"""Skill gap analysis: plain Python, no AI needed, so it is fast and predictable."""
import re


def _norm(s):
    return re.sub(r"[^a-z0-9+#]+", " ", str(s).lower()).strip()


def has_skill(required, owned):
    r = _norm(required)
    for o in owned:
        n = _norm(o)
        if not n:
            continue
        if r == n or (len(n) >= 3 and n in r) or (len(r) >= 3 and r in n):
            return True
    return False


def skill_gap(profile, career):
    tech_req = career.get("technical_skills", [])
    soft_req = career.get("soft_skills", [])
    tech_have = [s for s in tech_req if has_skill(s, profile["technical_skills"])]
    tech_missing = [s for s in tech_req if s not in tech_have]
    soft_have = [s for s in soft_req if has_skill(s, profile["non_technical_skills"])]
    soft_missing = [s for s in soft_req if s not in soft_have]
    priorities = [{"skill": s, "priority": "High" if i < 3 else ("Medium" if i < 5 else "Low")}
                  for i, s in enumerate(tech_missing)]
    pct = lambda a, b: round(100 * len(a) / len(b)) if b else 100
    others = [s for s in profile["technical_skills"] if not has_skill(s, tech_req)]
    return {
        "career": career.get("title"),
        "existing_skills": tech_have, "missing_skills": tech_missing,
        "existing_soft": soft_have, "skills_to_improve": soft_missing,
        "other_skills": others, "priorities": priorities,
        "technical_coverage": pct(tech_have, tech_req), "soft_coverage": pct(soft_have, soft_req),
    }
