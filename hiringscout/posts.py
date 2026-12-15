"""Read the posts the browser skill collected, and decide which ones are real, US hiring posts from a person who can help."""
import csv
import re

REQUIRED = ["post_url", "poster_name", "poster_title", "company", "post_text", "post_date", "location_text", "is_repost"]


def read_posts(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def check_input(rows):
    if rows and set(REQUIRED) - set(rows[0]):
        return ["Posts file is missing columns: " + ", ".join(sorted(set(REQUIRED) - set(rows[0]))) + "."]
    return []


def _has(words, text):
    return any(w in text for w in words)


def poster_type(title, text, rules):
    t = f" {(title or '').lower()} "
    if _has(rules["recruiter_words"], t):
        return "recruiter"
    if _has(rules["manager_words"], t) and _has(["my team", "i'm hiring", "i am hiring", "join us", "our team", "my group"], (text or "").lower()):
        return "hiring_manager"
    if _has(rules["manager_words"], t):
        return "hiring_manager"
    return "other"


def us_status(location, text, rules):
    blob = f" {(location or '').lower()} {(text or '').lower()} "
    if _has(rules["non_us_markers"], blob) and not _has(["united states", " usa", "remote (us", "remote us"], blob):
        return "non-US"
    if _has(rules["us_markers"], blob):
        return "US" if _has([m for m in rules["us_markers"] if m != "remote"], blob) else "check"
    return "check"


ROLE_RE = re.compile(r"(?:hiring|looking for|seeking|now hiring:?)\s+(?:a|an|our)?\s*([A-Z][\w &/,\-]{3,70}?)(?:\s+(?:to|at|in|for|who)\b|[.!\n:]|$)")


def find_role(text, titles):
    m = ROLE_RE.search(text or "")
    if m:
        return m.group(1).strip(" ,-")
    low = (text or "").lower()
    best = ""
    for g in titles["groups"].values():
        for t in g:
            if t.lower() in low and len(t) > len(best) and t.lower() not in titles["broad_words"]:
                best = t
    return best.title() if best else ""


def years_required(text):
    m = re.search(r"(\d+)\s*\+?\s*(?:-\s*\d+\s*)?years", (text or "").lower())
    return int(m.group(1)) if m else None


def classify(row, rules, titles):
    """Return the post with a decision: keep or skip, and why."""
    text = row["post_text"]
    low = text.lower()
    out = {**row, "poster_type": poster_type(row["poster_title"], text, rules), "role": find_role(text, titles),
           "us": us_status(row["location_text"], text, rules), "years_required": years_required(text), "decision": "keep", "reason": ""}
    if (row.get("is_repost") or "").strip().lower() in ("yes", "true", "1"):
        out.update(decision="skip", reason="Repost. Use the original post")
    elif not _has(rules["hiring_phrases"], low):
        out.update(decision="skip", reason="Not a hiring post")
    elif _has(rules["agency_words"], low) or _has(rules["agency_words"], f" {row['poster_title'].lower()} ") or _has(rules["agency_words"], f" {row['company'].lower()} "):
        out.update(decision="skip", reason="Staffing agency or third party")
    elif out["us"] == "non-US":
        out.update(decision="skip", reason="Role is outside the US")
    elif not out["role"]:
        out.update(decision="skip", reason="Could not find the role")
    return out
