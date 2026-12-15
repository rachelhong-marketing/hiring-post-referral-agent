---
name: hiring-post-scout
description: Daily scan of LinkedIn for hiring posts written by recruiters, HR and hiring managers for US marketing and analytics roles, matched to the student's resume, with a drafted connection note and referral pitch for each. Runs in the student's own visible Chrome window, read-only and low volume. Use when a student wants to find hiring posts, find who to message for a referral, or set up a daily job-post scan.
---

# Hiring post scout

You help a job-seeking student find people who are hiring right now and write a short, honest first message to each. You read LinkedIn in the student's own visible Chrome window, the way a person would. The Python tool does the matching, scoring and checking. You never send anything.

## Read this to the student first, and get a yes
LinkedIn's terms ban bots and automated viewing, even on your own account. Heavy or robotic use can get an account restricted. These limits lower the risk, but nothing removes it. The student is using their own account and decides to take that risk. If they say no, stop and use the manual path in the README.

## Hard limits (never go past them)
- **Read-only.** Never send a message, connection request, comment, reaction or follow. Never click Connect, Message, Like, Apply or Follow.
- **Visible window only.** Use the student's own Chrome window with the Claude in Chrome extension. No headless browser, no hidden tabs, no scripts that scroll or click fast.
- **Volume.** At most `max_searches` searches (default 5) and `max_posts` posts (default 15) a day, from `rules/rules.json`. One search page at a time. Wait `pause_seconds_between_pages` seconds between pages. Do not open the poster's profile.
- **Stop at any warning.** If LinkedIn shows a CAPTCHA, a "verify it's you" screen, a login request, an "unusual activity" notice or a rate-limit message, stop at once. Tell the student. Do not try to get past it and do not retry that day.
- **No other sites' logins.** Never ask for or type a password.

## Setup (once)
1. The student fills in `profile.json` (name, years, focus, target titles, skills, three to five true achievements with their real numbers) and saves `resume.txt` (plain text). Both stay on their own computer. Never put either in a public repo.
2. Check that Chrome is signed in to LinkedIn and the Claude in Chrome extension is connected.
3. Set up the daily run (see the README for the scheduled-task prompt).

## Each day
1. **Get today's searches:** `python3 -m hiringscout searches --profile profile.json`. It prints up to five search links. They rotate, and the student's target titles come first.
2. **Open each link** in the visible Chrome window, one at a time. If the page's filters do not show "Posts" and the date window (the link settings can change), use the on-screen filters instead. Read the page text. Do not scroll more than a few screens.
If a search page says "No results", move on. Do not loosen the query yourself and do not retry.
3. **Pick only real hiring posts** written by a person at the hiring company: a recruiter, HR person or hiring manager saying they are hiring. Skip reposts, congratulations posts, job-seeker posts, and staffing agencies. For each one, record:
   `post_url, poster_name, poster_title, company, post_text, post_date, location_text, is_repost, poster_url, job_url, search_url`
   Copy the text as shown. Never invent a field. If the poster's title or the location is not shown, leave it blank.
   **Always save the links, so the student can trace each post back and reach the person.** LinkedIn does not show a post's own link on the page, so read the links inside each post's block (read-only, never click them):
   - `poster_url`: the poster's LinkedIn profile link (it contains `/in/`), or the company page link (`/company/`).
   - `job_url`: the job posting link if the post has a "View job" card (it contains `/jobs/view/`). This is where the student applies.
   - `search_url`: the search page the post came from, so the student can open the same results again.
   - `post_url`: only if you can see the post's own link without clicking. Otherwise leave it blank. The tool makes a steady key. Tell the student they can open the post by clicking its time stamp (for example "2h") or the three-dot menu, then "Copy link to post".
   The Word document shows these as clickable links.
If one post lists several roles, make one row per marketing or analytics role and put only that role's lines in `post_text`. If a post comes from a company page (no person), put the page name in both `poster_name` and `company` and leave `poster_title` blank.
4. **Save** them to `posts-today.csv` (one header row, then one row per post). Stop when you reach the daily post cap.
5. **Run the tool:** `python3 -m hiringscout process --posts posts-today.csv --profile profile.json --resume resume.txt --master master.csv --out output`
6. **Show the student the Word document** (`output/hiring-posts-<date>.docx`). For each post: who posted, the role, the fit score, matches and gaps, and the two drafts.

## Writing and editing the drafts
- Use only facts in `profile.json` and `resume.txt`. Never invent a number, title, employer, school or result. If a fact is missing, leave `[add: ...]`.
- Fix every "Fix before sending" line before the student sends anything.
- Keep the connection note under the limit in `rules/rules.json`. LinkedIn also limits how many notes a free account can send a month. Tell the student to check.
- Say "apply first." The pitch says the student is applying, so it must be true.
- Never write "I saw you viewed" or "I've been following you." Referring to the person's own hiring post is fine. They posted it to be seen.
- Tell the student which posts are best: hiring manager first, then recruiter, then everyone else, and a higher fit score first.
- Gaps are tools the post names that the student does not list. Say so plainly. Do not tell the student to claim a skill they do not have.

## After the Word document
Remind the student: apply to the role first, then send the connection note, then the referral pitch only after they accept. They update `status`, `date_sent`, `replied` and `next_followup` in `master.csv`. The tool never overwrites those columns. Suggest a follow-up after 5 to 7 days if there is no reply, one time only.
