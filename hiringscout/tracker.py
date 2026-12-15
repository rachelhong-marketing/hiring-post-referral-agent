"""The master sheet (a CSV that opens in Excel) and the daily digest."""
import csv
import os

COLUMNS = ["date_found", "post_url", "poster_url", "job_url", "search_url", "poster_name", "poster_title", "poster_type", "company", "role", "us", "years_required", "fit", "matched_skills", "gaps",
           "connection_note", "referral_pitch", "check_problems", "status", "date_sent", "replied", "next_followup", "notes"]
KEEP = ["status", "date_sent", "replied", "next_followup", "notes"]


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def merge(master_rows, new_rows):
    """Add posts that are not in the sheet yet. Never touch a row the student already updated."""
    have = {r["post_url"] for r in master_rows}
    added = [r for r in new_rows if r["post_url"] not in have]
    return master_rows + added, added


def write(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def links_line(r):
    """Markdown links so the student can trace a post back and reach the person."""
    parts = []
    if r.get("poster_url"):
        parts.append(f"[Poster's LinkedIn profile]({r['poster_url']})")
    if r.get("job_url"):
        parts.append(f"[Job posting]({r['job_url']})")
    if r.get("post_url") and not r["post_url"].startswith("no-link:"):
        parts.append(f"[The post]({r['post_url']})")
    if r.get("search_url"):
        parts.append(f"[Search where it appeared]({r['search_url']})")
    return " · ".join(parts) if parts else "No link saved. Search LinkedIn for the poster's name and company."


def messages_rows(rows):
    return [[r["poster_name"], r["poster_type"], r["role"], r["company"], r["poster_url"], r["job_url"], r["connection_note"], r["referral_pitch"]] for r in rows if r["connection_note"]]


def digest(day, added, skipped, rules):
    L = [f"# Hiring posts for {day}", "",
         "Drafts only. Nothing is sent. Apply to the role first, then send the connection note. Send the referral pitch after they accept.", ""]
    rank = {"hiring_manager": 0, "team_member": 1, "recruiter": 2, "company_page": 3, "other": 4}
    for r in sorted(added, key=lambda r: (rank[r["poster_type"]], -int(r["fit"]))):
        L += [f"## {r['role']}, {r['company'] or 'company not named'} (fit {r['fit']})", "",
              f"{r['poster_name']}{', ' + r['poster_title'] if r['poster_title'] else ''} ({r['poster_type'].replace('_', ' ')}).", "", "Links: " + links_line(r), "",
              f"Matches: {r['matched_skills'] or 'none found'}. Gaps: {r['gaps'] or 'none'}." + (f" Asks for {r['years_required']}+ years." if r["years_required"] else ""), ""]
        if r["us"] == "check":
            L += ["Check the location is in the US before you apply.", ""]
        if r["check_problems"]:
            L += ["**Fix before sending:** " + r["check_problems"], ""]
        if r["poster_type"] == "company_page":
            L += ["Company page post, so there is no person to message. Apply with the job link, then look for the recruiter or the team lead at the company on LinkedIn.", ""]
        elif r["connection_note"]:
            L += ["Connection note:", "", "```text", r["connection_note"], "```", "", "After they accept:", "", "```text", r["referral_pitch"], "```", ""]
        else:
            L += ["Fit is below the cutoff, so no message was drafted.", ""]
    if skipped:
        L += ["## Skipped", ""] + [f"- {s['poster_name']} ({s['company']}): {s['reason']}" for s in skipped] + [""]
    return "\n".join(L)
