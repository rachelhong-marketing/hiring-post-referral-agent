import csv
import json
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from hiringscout import cli, drafts, match, posts, profile as P, searches, tracker  # noqa: E402
from hiringscout.data import load_json  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()

DATA = os.path.join(ROOT, "sample-data")
RULES = os.path.join(ROOT, "rules")
DAY = date(2026, 12, 15)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_json(os.path.join(RULES, "rules.json"))
        cls.titles = load_json(os.path.join(RULES, "titles.json"))
        cls.templates = load_json(os.path.join(RULES, "templates.json"))
        cls.prof = P.load(os.path.join(DATA, "profile.json"), os.path.join(DATA, "resume.txt"))
        cls.posts = {r["post_url"].rsplit("/", 1)[1]: posts.classify(r, cls.rules, cls.titles) for r in posts.read_posts(os.path.join(DATA, "posts-sample.csv"))}


class Searches(Base):
    def test_broad_words_are_not_searched(self):
        terms = {q["term"].lower() for q in searches.all_queries(self.titles, self.rules)}
        self.assertNotIn("marketing", terms)
        self.assertNotIn("trader", terms)

    def test_daily_cap_and_target_titles_first(self):
        todays = searches.todays(self.titles, self.rules, DAY.toordinal(), self.prof)
        self.assertEqual(len(todays), self.rules["daily"]["max_searches"])
        self.assertTrue(any("demand generation" in q["term"] or "marketing analyst" in q["term"] for q in todays[:3]))
        self.assertTrue(all(q["url"].startswith("https://www.linkedin.com/search/results/content/") for q in todays))
        self.assertTrue(all("United%20States" not in q["url"] for q in todays))  # too narrow: returned no results in a live test

    def test_rotation_changes_the_list(self):
        a = searches.todays(self.titles, self.rules, DAY.toordinal(), self.prof)
        b = searches.todays(self.titles, self.rules, DAY.toordinal() + 1, self.prof)
        self.assertNotEqual([q["term"] for q in a[2:]], [q["term"] for q in b[2:]])


class Classify(Base):
    def test_hiring_manager_post_is_kept(self):
        p = self.posts["p001"]
        self.assertEqual((p["decision"], p["poster_type"], p["us"]), ("keep", "hiring_manager", "US"))
        self.assertEqual(p["role"], "Demand Generation Manager")
        self.assertEqual(p["years_required"], 4)

    def test_recruiter_is_detected(self):
        self.assertEqual(self.posts["p002"]["poster_type"], "recruiter")

    def test_agency_non_us_non_hiring_and_repost_are_skipped(self):
        self.assertIn("hotlist", self.posts["p004"]["reason"].lower())
        self.assertIn("outside the US", self.posts["p005"]["reason"])
        self.assertEqual(self.posts["p006"]["reason"], "Not a hiring post")
        self.assertIn("Repost", self.posts["p007"]["reason"])


class LiveFindings(Base):
    def test_location_field_beats_a_us_mention_in_the_text(self):
        # a live post: remote roles in Latin America for a US supermarket chain
        self.assertEqual(posts.us_status("Colombia, Mexico, Argentina, or Peru (Remote)", "supporting a supermarket franchise across the United States", self.rules), "non-US")

    def test_blank_location_falls_back_to_the_text(self):
        self.assertEqual(posts.us_status("", "Remote (US). HubSpot.", self.rules), "US")
        self.assertEqual(posts.us_status("", "Great team, great culture", self.rules), "check")

    def _agency_row(self):
        return dict(posts.read_posts(os.path.join(DATA, "posts-sample.csv"))[0], poster_title="Talent lead", post_text="WE'RE HIRING. I'm partnering with a global manufacturer to recruit a Digital Marketing Manager in Pennsylvania, USA")

    def test_agency_recruiter_post_is_kept_and_labeled(self):
        out = posts.classify(self._agency_row(), self.rules, self.titles)
        self.assertEqual((out["decision"], out["poster_type"]), ("keep", "agency_recruiter"))

    def test_agency_posts_can_be_switched_off(self):
        out = posts.classify(self._agency_row(), dict(self.rules, include_agencies=False), self.titles)
        self.assertEqual((out["decision"], out["reason"]), ("skip", "Staffing agency or third party"))

    def test_contract_hotlist_posts_are_always_skipped(self):
        row = dict(self._agency_row(), post_text="WE'RE HIRING Digital Marketing Manager, Remote USA. C2C or W2 only, send resumes")
        self.assertIn("hotlist", posts.classify(row, self.rules, self.titles)["reason"].lower())

    def test_agency_recruiter_gets_a_draft_that_asks_for_the_company(self):
        c = posts.classify(self._agency_row(), self.rules, self.titles)
        d = drafts.draft(c, self.prof, self.templates)
        self.assertIn("which company", d["referral_pitch"])
        self.assertNotIn("I've applied", d["referral_pitch"])
        self.assertEqual(drafts.check(d, self.prof, self.rules), [])

    def test_post_without_a_link_gets_a_steady_key(self):
        r = {"poster_name": "Gabriela A.", "post_text": "I'm hiring! Head of Revenue Marketing"}
        self.assertEqual(posts.post_key(r), posts.post_key(dict(r)))
        self.assertTrue(posts.post_key(r).startswith("no-link:gabriela-a:"))


class Match(Base):
    def test_good_fit_scores_high_and_poor_fit_low(self):
        good = match.score(self.posts["p001"], self.prof, self.titles, self.rules)["fit"]
        poor = match.score(self.posts["p003"], self.prof, self.titles, self.rules)["fit"]
        self.assertGreaterEqual(good, 80)
        self.assertLess(poor, good - 30)

    def test_gaps_are_tools_the_student_lacks(self):
        s = match.score(self.posts["p003"], self.prof, self.titles, self.rules)
        self.assertIn("seo", s["gaps"])
        self.assertNotIn("hubspot", s["gaps"])

    def test_years_gap_lowers_the_score(self):
        p = dict(self.posts["p001"], years_required=12)
        self.assertLess(match.score(p, self.prof, self.titles, self.rules)["fit"], match.score(self.posts["p001"], self.prof, self.titles, self.rules)["fit"])


class Drafts(Base):
    def test_drafts_use_only_profile_facts_and_pass_checks(self):
        for k in ("p001", "p002"):
            d = drafts.draft(self.posts[k], self.prof, self.templates)
            self.assertEqual(drafts.check(d, self.prof, self.rules), [], k)
            self.assertIn(self.prof["years"], d["connection_note"])

    def test_note_is_within_the_character_limit(self):
        d = drafts.draft(self.posts["p001"], self.prof, self.templates)
        self.assertLessEqual(len(d["connection_note"]), self.rules["connection_note_max_chars"])

    def test_invented_number_and_watching_phrase_fail(self):
        d = drafts.draft(self.posts["p001"], self.prof, self.templates)
        d["referral_pitch"] += " I grew pipeline 400% and I noticed you viewed my profile."
        text = " ".join(m for s, m in drafts.check(d, self.prof, self.rules))
        self.assertIn("400%", text)
        self.assertIn("viewed", text)

    def test_missing_profile_fact_is_marked_not_invented(self):
        prof = dict(self.prof)
        prof.pop("focus")
        d = drafts.draft(self.posts["p001"], prof, self.templates)
        self.assertIn("[add: focus]", d["connection_note"])


class Pipeline(Base):
    def run_once(self, tmp, posts_path=None):
        return cli.run(posts_path or os.path.join(DATA, "posts-sample.csv"), os.path.join(DATA, "profile.json"), os.path.join(DATA, "resume.txt"),
                       os.path.join(tmp, "master.csv"), tmp, DAY)

    def test_full_run_writes_sheet_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = self.run_once(tmp)
            self.assertEqual(len(res["added"]), 3)
            self.assertTrue(os.path.exists(os.path.join(tmp, "hiring-posts-2026-12-15.docx")))
            self.assertEqual(res["added"][0]["poster_type"], "hiring_manager")  # hiring manager ranks first

    def test_rerun_adds_nothing_and_keeps_student_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            rows = tracker.read(os.path.join(tmp, "master.csv"))
            rows[0]["status"] = "connected"
            tracker.write(os.path.join(tmp, "master.csv"), rows)
            res = self.run_once(tmp)
            self.assertEqual(res["added"], [])
            self.assertEqual(tracker.read(os.path.join(tmp, "master.csv"))[0]["status"], "connected")

    def test_links_reach_the_sheet_and_the_word_document(self):
        import zipfile
        from xml.etree import ElementTree as ET
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            rows = tracker.read(os.path.join(tmp, "master.csv"))
            self.assertTrue(all(r["poster_profile_url"].startswith("https://linkedin.example/in/") for r in rows))
            path = os.path.join(tmp, "hiring-posts-2026-12-15.docx")
            z = zipfile.ZipFile(path)
            ET.fromstring(z.read("word/document.xml"))  # well-formed
            text = z.read("word/document.xml").decode("utf-8")
            rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
            self.assertIn("Connection note (send this first):", text)
            self.assertIn("After they accept (send this next):", text)
            self.assertIn("https://linkedin.example/in/poster-001", rels)
            self.assertIn("https://linkedin.example/jobs/view/1001", rels)
            self.assertFalse(os.path.exists(os.path.join(tmp, "digest-2026-12-15.md")))

    def test_word_file_escapes_special_characters(self):
        import zipfile
        from xml.etree import ElementTree as ET
        from hiringscout.docx_out import Doc
        with tempfile.TemporaryDirectory() as tmp:
            d = Doc()
            d.para(["R&D <lead> ", ("link", "https://x.example/a?b=1&c=2")])
            d.save(os.path.join(tmp, "a.docx"))
            z = zipfile.ZipFile(os.path.join(tmp, "a.docx"))
            ET.fromstring(z.read("word/document.xml"))
            ET.fromstring(z.read("word/_rels/document.xml.rels"))

    def test_each_poster_type_gets_its_own_ask(self):
        t = json.load(open(os.path.join(ROOT, "rules", "templates.json")))["referral_pitch"]
        self.assertIn("take a look at my application", t["hiring_manager"])
        self.assertIn("strong fit", t["hiring_manager"])
        self.assertNotIn("call", t["hiring_manager"].lower())
        self.assertIn("resume", t["recruiter"])
        self.assertNotIn("call", t["recruiter"].lower())
        for k in ("team_member", "other"):
            self.assertIn("15-minute quick call", t[k])
            self.assertIn("return the favor", t[k])

    def test_sheet_says_who_each_person_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            rows = tracker.read(os.path.join(tmp, "master.csv"))
            self.assertTrue(all(r["who_they_are"] and r["message_goal"] for r in rows))
            self.assertIn("Hiring manager", {r["who_they_are"] for r in rows})

    def test_missing_links_are_said_plainly(self):
        self.assertIn("No link found", " ".join(tracker.link_parts({"poster_profile_url": "", "job_url": "", "post_url": ""})))

    def test_daily_post_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = posts.read_posts(os.path.join(DATA, "posts-sample.csv"))
            many = [dict(src[0], post_url=f"https://linkedin.example/posts/x{i}") for i in range(self.rules["daily"]["max_posts"] + 15)]
            path = os.path.join(tmp, "many.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(src[0]))
                w.writeheader()
                w.writerows(many)
            self.assertEqual(len(self.run_once(tmp, path)["added"]), self.rules["daily"]["max_posts"])

    def test_logging_a_send_sets_a_follow_up_and_a_reply_clears_it(self):
        from datetime import date
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            master = os.path.join(tmp, "master.csv")
            rows = tracker.read(master)
            who = rows[0]["poster_name"]
            tracker.log_event(rows, who, "sent", date(2026, 12, 16), self.rules, "sent the connection note")  # a Wednesday
            self.assertEqual(rows[0]["next_followup"], "2026-12-23")  # five business days later
            self.assertEqual(tracker.due(rows, date(2026, 12, 22)), [])
            self.assertEqual(len(tracker.due(rows, date(2026, 12, 23))), 1)
            tracker.log_event(rows, who, "replied", date(2026, 12, 18), self.rules, "wants a call Thursday")
            self.assertEqual((rows[0]["status"], rows[0]["replied"], rows[0]["next_followup"]), ("replied", "2026-12-18", ""))
            self.assertIn("wants a call Thursday", rows[0]["notes"])
            self.assertEqual(tracker.due(rows, date(2026, 12, 30)), [])

    def test_unknown_name_is_explained_not_guessed(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            rows = tracker.read(os.path.join(tmp, "master.csv"))
            with self.assertRaises(SystemExit):
                tracker.log_event(rows, "Nobody Here", "sent", DAY, self.rules)

    def test_due_follow_ups_appear_in_the_next_report_and_logged_rows_survive_a_rerun(self):
        from datetime import timedelta
        with tempfile.TemporaryDirectory() as tmp:
            self.run_once(tmp)
            master = os.path.join(tmp, "master.csv")
            rows = tracker.read(master)
            tracker.log_event(rows, rows[0]["poster_name"], "sent", DAY, self.rules)
            tracker.write(master, rows)
            res = cli.run(os.path.join(DATA, "posts-sample.csv"), os.path.join(DATA, "profile.json"), os.path.join(DATA, "resume.txt"), master, tmp, DAY + timedelta(days=10))
            self.assertEqual(len(res["due"]), 1)
            self.assertEqual(tracker.read(master)[0]["status"], "sent")

    def test_post_url_column_is_optional_and_dropped_from_the_master_when_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.csv")
            src = posts.read_posts(os.path.join(DATA, "posts-sample.csv"))[:1]
            cols = ["poster_profile_url", "job_url", "poster_name", "poster_title", "company", "post_text", "post_date", "location_text", "is_repost"]
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                w.writerows(src)
            self.run_once(tmp, path)
            header = open(os.path.join(tmp, "master.csv"), encoding="utf-8").readline().strip().split(",")
            self.assertNotIn("post_url", header)
            self.assertEqual(header[2:4], ["poster_profile_url", "job_url"])

    def test_missing_columns_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.csv")
            with open(path, "w") as fh:
                fh.write("post_url,company\nx,y\n")
            with self.assertRaises(SystemExit):
                self.run_once(tmp, path)


class Hygiene(unittest.TestCase):
    def test_no_private_names_and_only_example_links(self):
        banned = [w[::-1] for w in ("nolispe", "tramlaw", "noinasnart", "reisnisub", "ratsuen")] + ["rachel", "@gmail", "hong"]
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "output")]
            for n in files:
                if n.endswith((".pyc", ".DS_Store")) or n in ("LICENSE", "test_hiringscout.py"):
                    continue
                with open(os.path.join(base, n), encoding="utf-8", errors="ignore") as fh:
                    text = fh.read().lower()
                for w in banned:
                    if w in ("rachel", "hong") and n == "README.md":
                        continue
                    self.assertNotIn(w, text, f"{w!r} found in {n}")
        for r in posts.read_posts(os.path.join(DATA, "posts-sample.csv")):
            self.assertIn("linkedin.example", r["post_url"])

class LiveTestFixes(unittest.TestCase):
    """Cases found in a live scan for director-level demand generation roles."""
    def setUp(self):
        self.rules = json.load(open(os.path.join(ROOT, "rules", "rules.json")))
        self.titles = json.load(open(os.path.join(ROOT, "rules", "titles.json")))

    def test_role_after_a_pipe(self):
        self.assertEqual(posts.find_role("We're Hiring | Global Director, Demand Generation | United States at Acme", self.titles), "Global Director, Demand Generation")

    def test_currently_hiring_counts(self):
        row = dict(post_url="", poster_name="A", poster_title="Recruiter", company="X", post_text="I'm currently hiring for Head of Demand Generation. Remote (US)",
                   post_date="", location_text="", is_repost="no")
        self.assertEqual(posts.classify(row, self.rules, self.titles)["decision"], "keep")

    def test_self_described_hiring_manager(self):
        self.assertEqual(posts.poster_type("Marketing Leader, Talent Acquisition", "I'm a hiring manager who sources for all my candidates.", self.rules), "hiring_manager")


if __name__ == "__main__":
    unittest.main()
