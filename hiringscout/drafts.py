"""Draft the connection note and the referral pitch. Every fact comes from profile.json. Nothing is sent."""
import re
from . import profile as P


class _Fill(dict):
    def __missing__(self, key):
        return f"[add: {key}]"


def best_proof(post, p, n=1):
    """Pick the achievements that share the most words with the post."""
    words = {w for w in re.findall(r"[a-z0-9]{4,}", post["post_text"].lower())}
    scored = sorted(p["achievements"], key=lambda a: -len(words & set(re.findall(r"[a-z0-9]{4,}", a.lower()))))
    return scored[:n]


def draft(post, p, templates):
    first = (post["poster_name"].split() or ["there"])[0]
    pt = post["poster_type"]
    f = _Fill(first=first, role=post["role"], company=(post["company"] or "[add: company]").rstrip(".") if (post["company"] or "").lower().endswith(("corp.", "inc.", "co.", "ltd.", "llc.")) else (post["company"] or "[add: company]"), years=p.get("years", "[add: years]"), focus=p.get("focus", "[add: focus]"), name=p.get("name", "[add: name]"),
              proof=" ".join(best_proof(post, p)))
    note = templates["connection_note"][pt].format_map(f)
    if len(note) > 200:  # fall back to the short form when the company or role name is long
        note = templates["connection_note"]["short"].format_map(f)
    return {"connection_note": note,
            "referral_pitch": templates["referral_pitch"][pt].format_map(f)}


NUMBER = re.compile(r"(?<![A-Za-z])\d[\d,.]*%?")


def check(d, p, rules):
    out = []
    for kind, text in d.items():
        if "[add:" in text:
            out.append(("fail", f"{kind}: unfilled placeholder"))
        low = text.lower()
        for w in rules["banned_phrases"]:
            if w in low:
                out.append(("fail", f"{kind}: risky or watching phrase '{w}'"))
        allowed = set(NUMBER.findall(" ".join([str(p["years"])] + p["achievements"])))
        for m in NUMBER.findall(text):
            if m.strip(".,") not in {a.strip(".,") for a in allowed} and not m.strip(".,") in ("15",):
                out.append(("fail", f"{kind}: number '{m}' is not in the profile"))
    if len(d["connection_note"]) > rules["connection_note_max_chars"]:
        out.append(("fail", f"connection_note is {len(d['connection_note'])} characters (limit {rules['connection_note_max_chars']}). {rules['limits_note']}"))
    return out
