"""Write the LinkedIn post searches the browser skill runs each day. Nothing here touches LinkedIn."""
from urllib.parse import quote


def all_queries(titles, rules):
    broad = set(titles["broad_words"])
    seen, terms = set(), []
    for g in ("b2b", "general", "b2c"):
        for t in titles["groups"][g]:
            if t.lower() not in seen and t.lower() not in broad:
                seen.add(t.lower())
                terms.append((g, t))
    phrases = rules["search_phrases"]
    out = []
    for i, (g, t) in enumerate(terms):
        q = f'({" OR ".join(phrases)}) "{t}"'
        out.append({"group": g, "term": t, "query": q})
    return out


def url(query, window="past-week"):
    return ("https://www.linkedin.com/search/results/content/?keywords=" + quote(query) +
            f"&datePosted=%22{window}%22&sortBy=%22date_posted%22")


def todays(titles, rules, day_ordinal, profile=None):
    """Pick today's searches. The list rotates so a week covers different terms, and the student's target titles come first."""
    qs = all_queries(titles, rules)
    n = rules["daily"]["max_searches"]
    want = [t.lower() for t in (profile or {}).get("target_titles", [])]
    exact = [q for q in qs if q["term"].lower() in want]
    close = [q for q in qs if q not in exact and any(w in q["term"].lower() for w in want)]
    # Target titles that are not in the term list still get their own search (for example "director of demand generation").
    known = {q["term"].lower() for q in qs}
    phrases = rules["search_phrases"]
    custom = [{"group": "target", "term": t, "query": f'({" OR ".join(phrases)}) "{t}"'}
              for t in (profile or {}).get("target_titles", []) if t.lower() not in known]
    first = custom + exact + close
    rest = [q for q in qs if q not in first]
    senior = any(w in t for t in want for w in rules.get("senior_words", []))
    if senior:  # a director should not be sent to coordinator and assistant posts
        junior = ("coordinator", "assistant", "associate", "specialist")
        rest = [q for q in rest if not any(j in q["term"].lower() for j in junior)]
    start = (day_ordinal * n) % max(len(rest), 1) if rest else 0
    rot = (rest[start:] + rest[:start]) if rest else []
    picked = (custom + exact + close[:3] + rot)[:n]
    for p in picked:
        p["url"] = url(p["query"], rules["daily"].get("window", "past-week"))
    return picked
