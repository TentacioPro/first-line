"""python -m unittest discover tests      (no key and no internet needed)"""
import contextlib, io, json, sys, tempfile, threading, unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
from checker import fix, languages, report, run
from checker.sarvam import Problem, Sarvam
from fake_sarvam import Fake

LINES = [t for t in run.tasks() if t["focus"] in ("3½", "108")]
HALF = next(t for t in LINES if t["focus"] == "3½")
SECRET, HIDDEN = "test-key", "hidden-model"


class Checker(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder, self.fake = Path(folder.name), Fake()
        self.work, self.docs = self.folder / "work", self.folder / "docs"
        threading.Thread(target=self.fake.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.fake.server_close); self.addCleanup(self.fake.shutdown)
        self.env()
        self.sarvam = Sarvam(self.folder / ".env", self.fake.url, pause=0)
        self.printed = io.StringIO()
        out = contextlib.redirect_stdout(self.printed); out.__enter__(); self.addCleanup(out.__exit__, None, None, None)
        self.good = HALF["text"].replace("3½", "மூன்றரை")
        self.fake.rewrite = self.good
        self.fake.heard = {HALF["text"]: HALF["text"].replace("3½", "த்ரீ"), self.good: self.good,
                           **{t["text"]: t["text"].replace(t["focus"], t["say"]) for t in LINES if t is not HALF}}

    def env(self, key=SECRET, **more):
        (self.folder / ".env").write_text("\n".join([f"SARVAM_API_KEY={key}", *(f"{k}={v}" for k, v in {"BETA_MODEL": HIDDEN, **more}.items())]), encoding="utf-8")

    def all_steps(self):
        run.run(self.sarvam, self.work, LINES)
        fix.fix(self.sarvam, self.work, LINES)
        return report.build(self.work, self.docs, LINES)

    def test_a_mistake_is_found_fixed_and_reported(self):
        page = self.all_steps()
        self.assertTrue(all(s["url"].startswith("https://") and s["about"] for s in page["sources"]))
        self.assertEqual(page["summary"]["beta"], {"pass": 1, "fail": 1, "unclear": 0})
        self.assertEqual(page["summary"]["fixed"], {"tried": 1, "pass": 1})
        row = next(t for t in page["tasks"] if t["focus"] == "3½")
        self.assertEqual((row["results"]["beta"]["failed_takes"], row["results"]["beta"]["severity"], row["fix"]["text"]), (3, "meaning", self.good))
        for file in [row["fix"]["audio"], *(t["audio"] for t in row["results"]["beta"]["takes"])]:
            self.assertTrue((self.docs / file).exists())

    def test_a_second_run_pays_for_nothing(self):
        self.all_steps()
        before = len(self.fake.seen)
        self.all_steps()
        self.assertEqual(len(self.fake.seen), before)

    def test_a_rewrite_that_still_fails_is_shown_as_failing(self):
        self.fake.rewrite = HALF["text"]
        page = self.all_steps()
        self.assertEqual(page["summary"]["fixed"], {"tried": 1, "pass": 0})
        self.assertEqual(json.loads((self.work / "fixes.json").read_text(encoding="utf-8"))[f"fix-{HALF['id']}"]["tries"], fix.TRIES)

    def test_only_a_persons_answers_about_failed_lines_are_counted(self):
        page = self.all_steps()
        self.assertEqual(page["summary"]["confirmed"], {"clips": 2, "yes": 2, "lines": 1})  # two recordings of the 3½ line
        self.assertEqual(report.confirmed([]), {"clips": 0, "yes": 0, "lines": 0})

    def test_other_languages_are_checked_for_the_missing_word(self):
        hindi = languages.plan()[0]
        half, both = hindi["lines"][0], hindi["lines"][2]
        self.assertTrue(languages.said_all(half, "आधा किलो चीनी चाहिए"))
        self.assertFalse(languages.said_all(half, "किलो चीनी चाहिए"))
        self.assertFalse(languages.said_all(both, "वहाँ जाने में एक शून्य एक पाँच दिन लगेंगे"))
        for language in languages.plan():
            for line in language["lines"]:
                self.assertTrue(languages.said_all(line, line["say"]), line["say"])
        self.fake.heard = {half["text"]: "किलो चीनी चाहिए", **{l["text"]: l["say"] for l in hindi["lines"][1:]}}
        data, problems = languages.run(self.sarvam, self.work, [hindi])
        self.assertEqual((problems, [(l["verdict"], l["failed"]) for l in languages.summary(data)[0]["lines"]]), ([], [("fail", 3), ("pass", 0), ("pass", 0)]))
        sent = [json.loads(body) for path, body in self.fake.seen if path == "/text-to-speech"]
        self.assertEqual({(s["language_code"], s["speaker"]) for s in sent}, {("hi-IN", hindi["speaker"])})

    def test_no_recordings_leaves_the_published_report_alone(self):
        self.all_steps()
        before = (self.docs / "data.json").read_bytes()
        with self.assertRaises(SystemExit):
            report.build(self.folder / "empty", self.docs, LINES)
        self.assertEqual((self.docs / "data.json").read_bytes(), before)

    def test_nothing_private_is_published_or_printed(self):
        self.all_steps()
        public = b"".join(p.read_bytes() for p in self.docs.rglob("*") if p.is_file()) + self.printed.getvalue().encode()
        for secret in (SECRET, HIDDEN):
            self.assertNotIn(secret.encode(), public)

    def test_each_problem_has_its_own_kind(self):
        def kind(**env):
            self.env(**env)
            with self.assertRaises(Problem) as caught:
                self.sarvam.speak("அ")
            return caught.exception.kind
        self.assertEqual([kind(key=""), kind(key="other"), kind(key="கீ"), kind(BETA_MODEL="")], ["no_key", "bad_key", "bad_key", "no_model"])
        for fail, name in ((402, "no_credits"), (400, "refused")):
            self.fake.fail = [(fail, "")]
            self.assertEqual(kind(), name)
        self.fake.fail = [(503, "")] * 4
        self.assertEqual(kind(), "busy")
        self.sarvam.calls = 0
        self.assertEqual(kind(MAX_CALLS=0), "limit")

    def test_one_failed_line_does_not_stop_the_others(self):
        self.fake.fail = [(400, "")]
        data, problems = run.run(self.sarvam, self.work, LINES, takes=1)
        self.assertEqual((problems, len(data)), (["refused"], 3))
        data, problems = run.run(self.sarvam, self.work, LINES, takes=1)
        self.assertEqual((problems, len(data)), ([], 4))


if __name__ == "__main__":
    unittest.main()
