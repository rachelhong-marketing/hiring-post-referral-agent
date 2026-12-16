# Scheduled task prompt

Copy this into a scheduled task in Claude (once a day, for example 8:30 on weekdays). The computer must be on and Chrome signed in to LinkedIn for it to run.

```text
Run the hiring-post-referral-agent skill for my job search. Use my visible Chrome window. Read only: never send anything, never click Connect, Message, Like or Apply. Stay inside the daily limits in rules/rules.json. For every post, save the poster's profile link and the job link if there is one (leave a link blank if you can't find it), so I can click through to each post and person. If LinkedIn shows a CAPTCHA, a verification screen or any warning, stop and tell me. Files are in <your folder>/hiring-post-referral-agent, with my profile.json, resume.txt and master.csv in its my-data folder. When you are done, show me the Word document.
```
