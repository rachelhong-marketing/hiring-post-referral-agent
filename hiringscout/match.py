"""Score how well a post fits the student. Uses only what is in the profile and resume."""
import re
from . import profile as P


def post_terms(text, titles, rules):
    low = text.lower()
    found = []
    for t in rules["tools"]:
        if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            found.append(t)
    for g in titles["groups"].values():
        for t in g:
            if t.lower() in low and t.lower() not in titles["broad_words"] and t.lower() not in found:
                found.append(t.lower())
    return found


def score(post, p, titles, rules):
    """Skills points come from tools and skills the post names. A post that names none gets half the skills points."""
    w = rules["score"]
    low = post["post_text"].lower()
    vocab = rules["tools"] + rules.get("skill_words", [])
    terms = [t for t in post_terms(post["post_text"], titles, rules) if t in vocab]
    terms += [t for t in rules.get("skill_words", []) if t not in terms and re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low)]
    have = [t for t in terms if P.mentions(p, t)]
    gaps = [t for t in terms if t not in have]
    skill_pts = round(w["skills"] * (len(have) / len(terms))) if terms else w["skills"] // 2
    role = (post["role"] or "").lower()
    targets = [t.lower() for t in p.get("target_titles", [])]
    rwords = set(re.findall(r"[a-z]+", role))
    full = any(t in role or role in t or set(re.findall(r"[a-z]+", t)) <= rwords for t in targets if role)
    title_pts = w["title"] if full else (w["title"] // 2 if any(P.mentions(p, x) for x in role.split() if len(x) > 4) else 0)
    need = post["years_required"]
    mine = int(re.sub(r"\D", "", str(p["years"])) or 0)
    years_pts = w["years"] if need is None or mine >= need else (w["years"] // 2 if mine >= need - 2 else 0)
    if any(w in f" {role} " or role.startswith(w) for w in rules["senior_words"]) and mine < rules["senior_min_years"]:
        years_pts = 0
        gaps = ["senior role: check you meet the level"] + gaps
    return {"fit": skill_pts + title_pts + years_pts, "matched": have, "gaps": gaps}
