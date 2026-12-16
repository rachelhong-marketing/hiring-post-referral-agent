"""Read the posts the browser skill collected, and decide which ones are real, US hiring posts from a person who can help."""
import csv
import re

REQUIRED = ["poster_name", "poster_title", "company", "post_text", "post_date", "location_text", "is_repost"]


def read_posts(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r.setdefault("post_url", "")  # the column is optional: LinkedIn rarely shows a post's own link
    return rows


def check_input(rows):
    if rows and set(REQUIRED) - set(rows[0]):
        return ["Posts file is missing columns: " + ", ".join(sorted(set(REQUIRED) - set(rows[0]))) + "."]
    return []


def _has(words, text):
    return any(w in text for w in words)


def poster_type(title, text, rules, name="", company=""):
    if not (title or "").strip() and name.strip() and name.strip().lower() == (company or "").strip().lower():
        return "company_page"
    t = f" {(title or '').lower()} "
    if _has(["i'm a hiring manager", "i am a hiring manager"], (text or "").lower().replace("’", "'")):
        return "hiring_manager"
    if _has(rules["recruiter_words"], t):
        return "recruiter"
    if _has(rules["manager_words"], t):
        return "hiring_manager"
    if _has(["join my team", "my team", "join our team", "i'm hiring", "i am hiring"], (text or "").lower().replace("#", "")):
        return "team_member"
    return "other"


def us_status(location, text, rules):
    """Trust the location field first. Only fall back to the post text when the location is blank or unclear."""
    loc = f" {(location or '').lower()} "
    explicit = ["united states", " usa", "remote (us", "remote us", "remote, us"]
    specific = [m for m in rules["us_markers"] if m != "remote"]
    if _has(rules["non_us_markers"], loc) and not _has(explicit, loc):
        return "non-US"
    if _has(specific, loc):
        return "US"
    blob = f" {(text or '').lower()} "
    if _has(rules["non_us_markers"], blob) and not _has(explicit, blob):
        return "non-US"
    if _has(specific, blob):
        return "US"
    return "check"


ROLE_RE = re.compile(r"(?:[Hh]iring|[Ll]ooking for|[Ss]eeking)\s*[!:,|]*\s+(?:for\s+)?(?:a|an|the|our)?\s*([A-Z][\w &/,\-]{3,70}?)(?:\s+(?:to|at|in|for|who)\b|\s\||[.!\n:(]|$)")
OF_RE = re.compile(r"\b((?:Head|Director|VP|Vice President|Senior Director|Senior Manager|Manager)\s+of\s+[A-Z][\w &/]{2,40}?)(?=\s+(?:at|and|to|in|for)\b|[.,!\n]|$)")
TITLE_RE = re.compile(r"\b((?:[A-Z&][\w&/\-]*\s){1,5}(?:Manager|Director|Specialist|Analyst|Coordinator|Associate|Lead|Engineer))\b")


def find_role(text, titles):
    for rx in (ROLE_RE, OF_RE, TITLE_RE):
        m = rx.search(text or "")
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
    low = text.lower().replace("#", "")
    is_agency = _has(rules["agency_words"], low) or _has(rules["agency_words"], f" {row['poster_title'].lower()} ") or _has(rules["agency_words"], f" {row['company'].lower()} ")
    out = {**row, "poster_type": poster_type(row["poster_title"], text, rules, row["poster_name"], row["company"]), "role": find_role(text, titles),
           "us": us_status(row["location_text"], text, rules), "years_required": years_required(text), "decision": "keep", "reason": ""}
    if (row.get("is_repost") or "").strip().lower() in ("yes", "true", "1"):
        out.update(decision="skip", reason="Repost. Use the original post")
    elif not _has(rules["hiring_phrases"], low):
        out.update(decision="skip", reason="Not a hiring post")
    elif _has(rules.get("agency_spam_words", []), f" {low} "):
        out.update(decision="skip", reason="Contract hotlist post (C2C, W2 only or 1099)")
    elif is_agency and not rules.get("include_agencies", True):
        out.update(decision="skip", reason="Staffing agency or third party")
    elif out["us"] == "non-US":
        out.update(decision="skip", reason="Role is outside the US")
    elif not out["role"]:
        out.update(decision="skip", reason="Could not find the role")
    elif not _has(rules["role_words"], out["role"].lower()):
        out.update(decision="skip", reason=f"'{out['role']}' is not a marketing or analytics role")
    if is_agency and out["decision"] == "keep" and out["poster_type"] != "company_page":
        out["poster_type"] = "agency_recruiter"
    return out


def post_key(row):
    """LinkedIn's page text does not show a post's link. Build a steady key from who posted what, so the same post is never added twice."""
    import hashlib
    h = hashlib.sha1(((row.get("poster_name") or "") + "|" + (row.get("post_text") or "")[:200]).encode("utf-8")).hexdigest()[:10]
    return "no-link:" + re.sub(r"\W+", "-", (row.get("poster_name") or "unknown").lower()).strip("-") + ":" + h
