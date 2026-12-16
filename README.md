# Hiring Post Referral Agent

Find the people who are hiring right now, and write a short, honest first message to each one.

Hiring managers and recruiters often post on LinkedIn when a role opens. A person who reaches out to them quickly, with a clear match to the job, has a better chance of a referral than a person who only applies online. This tool does the daily searching and matching so a job seeker can spend their time on the messages that count.

It is a small Python tool plus a Claude skill. The skill reads LinkedIn in the job seeker's own visible Chrome window, like a person would. The Python tool checks the posts, matches them to a resume, scores the fit, and drafts a connection note and a referral pitch for each one. **It never sends anything.** The person reads every draft, edits it and sends it.

All sample data is made up. Python 3 only, no packages to install.

## Read this first: the LinkedIn risk

LinkedIn's terms ban bots and automated viewing, even on your own account. Heavy or robotic use can get an account restricted, and a restricted account hurts a job search. The limits below lower the risk. They do not remove it. Use it on your own account only if you accept that.

| Limit | Default |
|---|---|
| Read-only: never sends, connects, comments, likes or applies | Always |
| Runs in your own visible Chrome window, not a hidden browser | Always |
| Searches a day | 12 (the most we recommend) |
| Posts saved a day | 40 (the most we recommend) |
| Pause between pages | 8 seconds |
| Opens the poster's profile | Never |
| Stops at any CAPTCHA, verification or warning | Always, and does not retry that day |

If you would rather not use LinkedIn this way, use the manual path: run the search links yourself, paste each post into the posts file, and run the same tool.

## Where to find the messages

Each run writes one Word document, `hiring-posts-<date>.docx`, to the output folder. It is the page to read and edit. For each post it shows who posted, the role, clickable links, the fit score, and both drafted messages in shaded boxes that are easy to copy. Posts the tool skipped are listed at the end with the reason. The running sheet, `master.csv`, opens in Excel and has the same messages in its `connection_note` and `referral_pitch` columns.

## What it does each day

1. **Searches.** It writes up to twelve LinkedIn post searches from your target titles, such as ("I'm hiring" OR "join my team") with "demand generation", for the past week. It does not put "United States" in the search, because that returned no results in a live test. The US filter happens afterward. The list rotates so a week covers different roles.
2. **Reads the posts.** The Claude skill opens each search in your visible Chrome window and saves the real hiring posts written by a recruiter, HR person or hiring manager.
3. **Filters.** It drops reposts, posts that are not hiring posts, contract "C2C or W2 only" hotlist posts, roles outside the US (it trusts the location field first), and roles that are not marketing or analytics. It labels each poster as hiring manager, team member, recruiter, agency recruiter, company page or someone else, and flags senior roles the student may be too junior for.
4. **Matches.** It scores each post against your resume out of 100: your skills and tools against the ones the post names (50 points), the role against your target titles (30), and the years the post asks for against yours (20). It lists the tools the post names that are not on your resume, as gaps.
5. **Drafts.** For each good fit it writes a short connection note and a follow-up for after they accept. The follow-up is different for a hiring manager (please review my application), a recruiter (may I send my resume), and a team member or someone else (a referral chat). Company pages get no message, because there is no person. Every fact comes from your `profile.json`. A number that is not in your profile fails the check. Each follow-up is signed with the student's real name from their profile, and the Word document says which name it used.
6. **Tracks.** New posts go into one master sheet (a CSV that opens in Excel) and a daily Word document. Hiring managers are listed first, then team members and recruiters. The sheet has `who_they_are` and `message_goal` columns. Your status columns are never overwritten.

Example: [daily Word document](docs/example-hiring-posts.docx), [master sheet](docs/example-master-sheet.csv).

## What a live test showed

I ran four searches in a real signed-in Chrome window, read-only. What I learned:

- Searches for the past 24 hours were mostly third-party recruiters: agencies, "C2C hotlist" posts, and roles outside the US. The filters dropped the hotlist posts and the roles outside the US. Agency recruiters are now kept and labeled (see below).
- Adding "United States" to the search returned no results. The search is now simpler, and the tool does the US check.
- Posts from real hiring managers and team members do exist ("I'm hiring", "join my team"), but there are only a handful a week per role. Expect a few good posts a day, not dozens.
- LinkedIn's page text does not include each post's own link, but it does include the poster's profile link and, when there is one, the job link. The tool saves those, and keeps a hidden ID so the same post is never added twice.
- Seniority matters: most posts were for Head or Director roles. The tool flags these so a mid-level student does not waste a message.

A second live test searched for marketing coordinator, marketing associate and digital marketing coordinator, for an entry-level student. Of 11 posts, 6 were kept: one from a hiring manager, one from a group post, one from a team member, and three from company pages (no person to message). The other 5 were dropped for being outside the US or from a staffing recruiter. The company-page posts are kept because they are still real US jobs, but the Word document says there is no one to message and to look for the recruiter or team lead.

## What you give it

| File | What it is |
|---|---|
| `profile.json` | Your name, years of experience, focus, target titles, skills, and three to five true achievements with your real numbers. Drafts use only this |
| `resume.txt` | Your resume as plain text, used to match skills |
| `posts-today.csv` | Written by the skill each day: poster name and title, company, post text, date, location, repost or not, and the poster profile and job links |
| `master.csv` | Your running sheet. Created on the first run |
| `rules/` | Your search terms (`titles.json`), limits and scoring (`rules.json`), and message templates (`templates.json`) |

Keep `profile.json`, `resume.txt` and `master.csv` in a private folder on your own computer. Do not put them in a public repo.

## Links: tracing each post back

Every post in the Word document and master sheet comes with clickable links, so the student can see where it came from and reach the person:

- **Poster's LinkedIn profile:** the person to message.
- **Job posting:** the "View job" link on the post, where the student applies.
- **The post itself:** LinkedIn does not show a post's own link on the page. The student can click the post's time stamp (for example "2h"), or the three-dot menu and then "Copy link to post". The skill never clicks, so it saves the profile and job links instead and leaves the post link blank.

If you paste posts in by hand, always include the post link and the poster's profile link in the same row. A link the tool cannot find is left blank in the sheet. It is never filled with a placeholder. The last column, `post_id`, is an internal ID used only to avoid adding the same post twice, so you can ignore it.

## How the messages are written

- **Connection note** (short, within the limit in `rules.json`): who you are, the role, your years and focus, and that you are applying. LinkedIn changes the note length and how many notes a free account can send a month, so check the current limits.
- **Referral pitch** (after they accept): the follow-up depends on who the person is. The sheet has a `who_they_are` column and a `message_goal` column, so you can see it at a glance.
  - **Hiring manager:** "I think I'm a strong fit. Could you take a look at my application? I'd greatly appreciate it." They decide who gets hired, so the ask is about the application.
  - **Recruiter:** asks if it's okay to send your resume.
  - **Team member or someone else:** a referral ask. You are interested in their experience at the company, ask for a 15-minute quick call, and offer to return the favor.
  - **Company page:** no message. There is no person.
- **Check who the person is.** The tool decides from the poster's headline and what the post says. It can be wrong. A poster who runs a different team, or a company that posts many roles, may not be the person who decides on the hire. Read the headline before you send.
- **Apply first.** The pitch says you are applying, so it should be true.
- It never says "I saw you viewed" or "I've been following you". Mentioning the person's own hiring post is fine. They posted it to be seen.

## Set it up

You need two things first: [Claude Code](https://claude.com/claude-code) and the Claude in Chrome extension, with Chrome signed in to LinkedIn. Then:

1. Open Claude Code in any folder.
2. Say: **"Download github.com/rachelhong-marketing/hiring-post-referral-agent and set it up for me."**
3. Claude downloads the tool, then asks you a few questions (your experience, target roles, skills, achievements) and asks for your resume. It writes your private files for you. You do not edit anything.
4. Claude explains the LinkedIn risk and asks for your yes, then runs the scan in your visible Chrome window and gives you a Word document.
5. Read it, edit the drafts, and send the ones you want yourself.

Your profile and resume stay in a `my-data/` folder on your own computer. It is git-ignored and never uploaded. To run it again later, open the folder in Claude Code and say "Run the hiring-post-referral-agent skill." You can also set up a daily run with the [scheduled task prompt](docs/scheduled-task-prompt.md); the computer must be on and Chrome signed in.

Prefer to do it by hand? Click the green **Code** button, choose **Download ZIP**, unzip it, copy `sample-data/profile.json` to `my-data/profile.json`, fill it in, and save your resume as `my-data/resume.txt`.

## Try it with the sample data

```
python3 -m hiringscout searches --profile sample-data/profile.json
python3 -m hiringscout process --posts sample-data/posts-sample.csv --profile sample-data/profile.json --resume sample-data/resume.txt --master output/master.csv --out output
python3 -m unittest discover -s tests
```

## What this does not do

- It does not send messages, connection requests, comments or likes, and it does not apply to jobs.
- It does not log in for you, keep a session, or run on a server. It uses your own open browser.
- It does not get past CAPTCHAs or warnings. It stops.
- It does not know your real resume. It cannot tell whether a fact in your profile is true, so check every draft.
- A fit score is a guide. It is not a prediction that you will get an interview.
- A referral is never guaranteed.

## Files

```
hiringscout/               searches, posts, profile, match, drafts, tracker, cli
rules/                     titles.json, rules.json, templates.json
sample-data/               made-up profile, resume and posts
tests/test_hiringscout.py  27 tests, including a check for private names
.claude/skills/            the Claude skill (daily browser scan and writing rules)
docs/                      example Word document and master sheet, scheduled task prompt
```

## About the author

Built by Rachel Hong, a career coach and B2B marketing adviser. More at [Accelerator Consulting](https://acceleratorsconsulting.com).


## Tracking your outreach

The master sheet has `status`, `date_sent`, `replied`, `next_followup` and `notes` for every person, and the tool never overwrites what is in them. You tell Claude what happened, in plain words, and it updates the sheet:

- "I sent Cat the connection note": status `sent`, and a follow-up date five business days away.
- "Cat replied, she wants a call Thursday": status `replied`, with your note, and the follow-up date is cleared.
- "I nudged Tom", "Tom is interviewing me", "close that one".

Each day's Word document opens with a **Follow-ups due** section: people you messaged who have not been marked as replied, and whose date has come. The wait is `followup_business_days` in `rules/rules.json` (default 5).

The tool cannot see replies by itself. It never opens your LinkedIn messages or inbox, so you tell Claude when someone answers. It only edits your sheet.

## Agency and search recruiters

Recruiters who hire for a client (staffing firms, executive search) are kept and labeled "Agency recruiter". Many real director-level roles come through them. They cannot refer you inside the company, so the draft is different: it asks which company the role is at, then offers your resume. The Word document also reminds you to look for the company's own job post.

Contract hotlist posts ("C2C", "W2 only", "1099") are always skipped, because they are contract-staffing lists, not real openings. To turn agency recruiters off, set `include_agencies` to `false` in `rules/rules.json`.

## Why the daily limits are 12 searches and 40 posts

There is no technical limit in the tool. The limit is about your LinkedIn account. LinkedIn bans automated viewing and does not say what volume triggers a restriction, so these numbers are the most we recommend, not a guarantee. Raising them above this adds account risk for little gain, because real hiring-manager posts are few. Run it once a day, keep the 8-second pauses, and stop if LinkedIn shows any warning. You can change `max_searches` and `max_posts` in `rules/rules.json`.
