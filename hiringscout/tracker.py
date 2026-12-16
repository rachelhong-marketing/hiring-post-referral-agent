"""The master sheet (a CSV that opens in Excel) and the daily digest."""
import csv
import os
from datetime import date, timedelta

COLUMNS = ["date_found", "poster_name", "poster_profile_url", "job_url", "post_url", "poster_title", "who_they_are", "message_goal", "poster_type", "company", "role", "fit", "us", "years_required", "matched_skills", "gaps",
           "connection_note", "referral_pitch", "check_problems", "status", "date_sent", "replied", "next_followup", "notes", "post_id"]
KEEP = ["status", "date_sent", "replied", "next_followup", "notes"]


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def merge(master_rows, new_rows):
    """Add posts that are not in the sheet yet. Never touch a row the student already updated."""
    have = {r.get("post_id") or r.get("post_url") for r in master_rows}
    added = [r for r in new_rows if r["post_id"] not in have]
    return master_rows + added, added


def write(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        cols = [c for c in COLUMNS if c != "post_url" or any((r.get("post_url") or "").strip() for r in rows)]
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def link_parts(r):
    """Clickable links so the student can trace a post back and reach the person."""
    parts = []
    for label, key in (("Poster's LinkedIn profile", "poster_profile_url"), ("Job posting", "job_url"), ("The post", "post_url")):
        v = r.get(key, "")
        if v:
            parts += [(label, v), "  ·  "]
    return parts[:-1] if parts else ["No link found. Search LinkedIn for the poster's name and company."]


EVENTS = {"sent": "sent", "nudged": "nudged", "replied": "replied", "interview": "interview", "closed": "closed"}


def add_business_days(day, n):
    while n > 0:
        day += timedelta(days=1)
        if day.weekday() < 5:
            n -= 1
    return day


def find_row(rows, who):
    """Find one person in the sheet by name. Say so plainly if there is no match or more than one."""
    key = who.strip().lower()
    hits = [r for r in rows if r["poster_name"].lower() == key] or [r for r in rows if key and key in r["poster_name"].lower()]
    if not hits:
        raise SystemExit(f"No one called '{who}' is in the sheet. Names there: " + ", ".join(sorted({r['poster_name'] for r in rows})))
    if len(hits) > 1:
        raise SystemExit(f"More than one match for '{who}': " + "; ".join(f"{r['poster_name']} ({r['company']}, {r['role']})" for r in hits) + ". Use the full name, or add the company.")
    return hits[0]


def log_event(rows, who, event, day, rules, note=""):
    """Record what the student did or heard. Nothing here touches LinkedIn."""
    if event not in EVENTS:
        raise SystemExit("Event must be one of: " + ", ".join(EVENTS))
    r = find_row(rows, who)
    wait = rules.get("followup_business_days", 5)
    r["status"] = event
    if event in ("sent", "nudged"):
        r["date_sent"] = r["date_sent"] or day.isoformat()
        r["next_followup"] = add_business_days(day, wait).isoformat()
    else:
        r["next_followup"] = ""
    if event in ("replied", "interview"):
        r["replied"] = r["replied"] or day.isoformat()
    if note:
        r["notes"] = (r["notes"] + " | " if r["notes"] else "") + f"{day.isoformat()}: {note}"
    return r


def due(rows, day):
    """People who were messaged, have not answered, and whose follow-up date has come."""
    return [r for r in rows if r.get("status") in ("sent", "nudged") and r.get("next_followup") and r["next_followup"] <= day.isoformat()]


def digest_docx(path, day, added, skipped, rules, name="", due_rows=()):
    """The Word document a person reads and edits: each post, its links, and both drafted messages."""
    from .docx_out import Doc
    d = Doc()
    d.heading(f"Hiring posts for {day}", 1)
    d.para("Drafts only. Nothing is sent. Apply to the role first, then send the connection note. Send the referral pitch after they accept.", italic=True)
    if name:
        d.para(f"Every follow-up is signed with your real name from setup: {name}. Change it in my-data/profile.json if it is wrong.", italic=True)
    if due_rows:
        d.heading("Follow-ups due", 2)
        d.para("You messaged these people and have not logged a reply. If they still have not answered, send a short, polite nudge, then tell Claude \"I nudged <name>\".", italic=True)
        for r in due_rows:
            d.para([f"{r['poster_name']}, {r['role']} at {r['company'] or 'company not named'}. Sent {r['date_sent']}, follow-up was due {r['next_followup']}."], bold=True)
            d.para(["Links: "] + link_parts(r))
            if r.get("notes"):
                d.para("Notes: " + r["notes"])
    rank = {"hiring_manager": 0, "team_member": 1, "recruiter": 2, "agency_recruiter": 3, "company_page": 4, "other": 5}
    for r in sorted(added, key=lambda r: (rank[r["poster_type"]], -int(r["fit"]))):
        d.heading(f"{r['role']}, {r['company'] or 'company not named'} (fit {r['fit']})", 2)
        who = r["poster_name"] + (", " + r["poster_title"] if r["poster_title"] else "")
        d.para([who], bold=True)
        d.para("Who they are: " + r["who_they_are"] + ". Goal of the message: " + r["message_goal"] + ".")
        d.para(["Links: "] + link_parts(r))
        d.para(f"Matches: {r['matched_skills'] or 'none found'}. Gaps: {r['gaps'] or 'none'}." + (f" Asks for {r['years_required']}+ years." if r["years_required"] else ""))
        if r["us"] == "check":
            d.para("Check the location is in the US before you apply.", italic=True)
        if r["check_problems"]:
            d.para("Fix before sending: " + r["check_problems"], bold=True, color="C00000")
        if r["poster_type"] == "agency_recruiter":
            d.para("Agency or search recruiter. They hire for a client, so they cannot refer you inside the company. Ask which company it is before you send your resume, and apply directly if you can find the company's own job post.", italic=True)
        if r["poster_type"] == "company_page":
            d.para("Company page post, so there is no person to message. Apply with the job link, then look for the recruiter or the team lead at the company on LinkedIn.", italic=True)
        elif r["connection_note"]:
            d.message("Connection note (send this first):", r["connection_note"])
            d.message("After they accept (send this next):", r["referral_pitch"])
        else:
            d.para("Fit is below the cutoff, so no message was drafted.", italic=True)
    if skipped:
        d.heading("Skipped", 2)
        for sk in skipped:
            d.para(f"{sk['poster_name']} ({sk['company'] or 'company not named'}): {sk['reason']}")
    d.save(path)
