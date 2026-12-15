import argparse
import os
import sys
from datetime import date

from . import drafts, match, posts, profile as P, searches, tracker
from .data import load_json

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, "..", "rules")


def run(posts_path, profile_path, resume_path, master_path, out_dir, day, rules_dir=RULES):
    rules, titles, templates = (load_json(os.path.join(rules_dir, f)) for f in ("rules.json", "titles.json", "templates.json"))
    prof = P.load(profile_path, resume_path)
    problems = P.check(prof)
    rows = posts.read_posts(posts_path)
    problems += posts.check_input(rows)
    if problems:
        raise SystemExit("Fix the input files first:\n- " + "\n- ".join(problems))
    for r in rows:
        if not (r.get("post_url") or "").strip():
            r["post_url"] = posts.post_key(r)
    cap = rules["daily"]["max_posts"]
    kept, skipped = [], []
    for r in rows:
        c = posts.classify(r, rules, titles)
        (kept if c["decision"] == "keep" else skipped).append(c)
    new_rows = []
    for c in kept:
        s = match.score(c, prof, titles, rules)
        row = {**c, "date_found": day.isoformat(), "fit": s["fit"], "matched_skills": ", ".join(s["matched"]), "gaps": ", ".join(s["gaps"]),
               "poster_url": c.get("poster_url", ""), "job_url": c.get("job_url", ""), "search_url": c.get("search_url", ""), "connection_note": "", "referral_pitch": "", "check_problems": "", "status": "new", "date_sent": "", "replied": "", "next_followup": "", "notes": ""}
        if s["fit"] >= rules["min_fit_to_draft"] and c["poster_type"] != "company_page":
            d = drafts.draft(c, prof, templates)
            row.update(d)
            row["check_problems"] = "; ".join(m for sev, m in drafts.check(d, prof, rules))
        new_rows.append(row)
    rank = rules["priority"]
    new_rows.sort(key=lambda r: (-rank[r["poster_type"]], -int(r["fit"])))
    master = tracker.read(master_path)
    master, added = tracker.merge(master, new_rows[:cap])
    tracker.write(master_path, master)
    os.makedirs(out_dir, exist_ok=True)
    from . import exports
    exports.write_csv(os.path.join(out_dir, f"messages-{day.isoformat()}.csv"),
                      ["poster", "poster_type", "role", "company", "poster_profile_link", "job_link", "connection_note", "referral_pitch"], tracker.messages_rows(added))
    with open(os.path.join(out_dir, f"digest-{day.isoformat()}.md"), "w", encoding="utf-8") as fh:
        fh.write(tracker.digest(day.isoformat(), added, skipped, rules))
    return {"added": added, "skipped": skipped, "total": len(master)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hiringscout", description="Find hiring posts, match them to a resume, draft connection notes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("searches", help="write today's LinkedIn post searches for the browser skill")
    s.add_argument("--profile")
    s.add_argument("--date")
    s.add_argument("--rules", default=RULES)
    r = sub.add_parser("process", help="read collected posts, match, draft, update the master sheet")
    r.add_argument("--posts", required=True)
    r.add_argument("--profile", required=True)
    r.add_argument("--resume")
    r.add_argument("--master", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--date")
    r.add_argument("--rules", default=RULES)
    a = ap.parse_args(argv)
    day = date.fromisoformat(a.date) if a.date else date.today()
    if a.cmd == "searches":
        rules, titles = (load_json(os.path.join(a.rules, f)) for f in ("rules.json", "titles.json"))
        prof = load_json(a.profile) if a.profile else None
        for q in searches.todays(titles, rules, day.toordinal(), prof):
            print(f"{q['group']}\t{q['term']}\t{q['url']}")
        return
    res = run(a.posts, a.profile, a.resume, a.master, a.out, day, a.rules)
    print(f"Added {len(res['added'])} posts, skipped {len(res['skipped'])}. Master sheet has {res['total']} rows.")
