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
    first = [q for q in qs if any(w in q["term"].lower() or q["term"].lower() in w for w in want)]
    rest = [q for q in qs if q not in first]
    start = (day_ordinal * n) % max(len(rest), 1) if rest else 0
    rot = (rest[start:] + rest[:start]) if rest else []
    picked = (first[:2] + rot)[:n]
    for p in picked:
        p["url"] = url(p["query"], rules["daily"].get("window", "past-week"))
    return picked
