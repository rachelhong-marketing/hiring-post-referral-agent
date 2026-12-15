import json
import re


def load(profile_path, resume_path=None):
    with open(profile_path, encoding="utf-8") as fh:
        p = json.load(fh)
    p["resume_text"] = ""
    if resume_path:
        with open(resume_path, encoding="utf-8") as fh:
            p["resume_text"] = fh.read()
    return p


def check(p):
    need = ["name", "years", "focus", "skills", "achievements"]
    miss = [k for k in need if not p.get(k)]
    return [f"profile.json is missing: {', '.join(miss)}."] if miss else []


def terms(p):
    """Everything the student can honestly claim: listed skills plus words in the resume."""
    return {s.lower() for s in p.get("skills", [])}


def mentions(p, term):
    blob = (p.get("resume_text", "") + " " + " ".join(p.get("skills", [])) + " " + " ".join(p.get("achievements", []))).lower()
    t = term.lower()
    forms = {t, t[:-1] if t.endswith("s") and len(t) > 4 else t}
    return any(re.search(r"(?<![a-z0-9])" + re.escape(f) + r"(?![a-z0-9])", blob) for f in forms)
