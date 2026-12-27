"""python -m unittest discover tests      (no key and no internet needed)"""
import contextlib, io, json, sys, tempfile, threading, unittest, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import server
from fake_sarvam import Fake

SECRET = "test-key"


class EarTest(unittest.TestCase):
    def setUp(self):
        other = mock.patch.dict("os.environ", {"SARVAM_API_KEY": SECRET, "TTS_MODEL": "from-elsewhere"})
        other.start(); self.addCleanup(other.stop)  # a key set elsewhere on the computer must be ignored
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.fake = self.run_server(Fake())
        self.app = server.App(self.folder / ".env", self.folder, self.fake.url, pause=0)
        self.web = self.run_server(ThreadingHTTPServer(("127.0.0.1", 0), server.handler(self.app)))
        self.base = f"http://127.0.0.1:{self.web.server_port}"
        self.printed = io.StringIO()
        out = contextlib.redirect_stdout(self.printed); out.__enter__(); self.addCleanup(out.__exit__, None, None, None)
        self.env()

    def run_server(self, s):
        threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        return s

    def env(self, key=SECRET, **more):
        (self.folder / ".env").write_text("\n".join([f"SARVAM_API_KEY={key}"] + [f"{k}={v}" for k, v in more.items()]), encoding="utf-8")

    def ask(self, path, data=None, headers=None):
        request = urllib.request.Request(self.base + path, None if data is None else json.dumps(data).encode(),
                                         {"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(request, timeout=10) as r:
                status, body = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
        self.assertNotIn(SECRET.encode(), body)
        return status, body if path.startswith("/audio") else json.loads(body)

    def test_speaks_once_then_uses_the_saved_audio(self):
        status, first = self.ask("/api/speak", {"id": 1})
        self.assertEqual((status, first["saved"]), (200, False))
        self.assertEqual(self.ask(first["audio"])[1][:4], b"RIFF")
        self.assertTrue(self.ask("/api/speak", {"id": 1})[1]["saved"])
        self.assertEqual(len(self.fake.seen), 1)
        sent = json.loads(self.fake.seen[0][1])
        self.assertEqual((sent["language_code"], sent["model"], sent["enable_preprocessing"]), ("ta-IN", "bulbul:v4-flash", True))

    def test_double_click_pays_once(self):
        with ThreadPoolExecutor(6) as pool:
            replies = list(pool.map(lambda _: self.ask("/api/speak", {"id": 2})[0], range(6)))
        self.assertEqual((replies, len(self.fake.seen)), ([200] * 6, 1))

    def test_each_problem_has_its_own_message(self):
        self.env(key="")
        self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], "no_key")
        self.env(key="other")
        self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], "bad_key")
        self.env(key="கீ")
        self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], "bad_key")
        self.env()
        for fail, kind in (((402, "insufficient_quota_error"), "no_credits"), ((429, "seat_budget_exhausted_error"), "no_credits"),
                           ((400, "invalid_request_error"), "refused")):
            self.fake.fail = [fail]
            self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], kind)
        self.fake.fail = [(503, "")] * 3
        self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], "busy")
        self.fake.fail = [(429, "rate_limit_exceeded_error")]
        self.assertEqual(self.ask("/api/speak", {"id": 1})[0], 200)
        self.app.sarvam = "http://127.0.0.1:9"
        self.assertEqual(self.ask("/api/speak", {"id": 3})[1]["kind"], "network")

    def test_no_sound_back_is_not_saved(self):
        self.fake.sound = ""
        self.assertEqual(self.ask("/api/speak", {"id": 1})[1]["kind"], "empty")
        self.assertEqual(list(self.folder.glob("audio/*")), [])

    def test_call_limit(self):
        self.env(MAX_CALLS=1)
        self.ask("/api/speak", {"id": 1})
        self.assertEqual(self.ask("/api/speak", {"id": 2})[1]["kind"], "limit")
        self.assertEqual(self.ask("/api/speak", {"id": 1})[0], 200)

    def test_marks_are_saved_and_survive_a_restart(self):
        self.assertEqual(self.ask("/api/mark", {"id": 18, "mark": "wrong", "words": [0], "note": " ழ sounded like ல "})[0], 200)
        again = server.App(self.folder / ".env", self.folder).state()["lines"][17]["result"]
        self.assertEqual((again["mark"], again["words"], again["note"]), ("wrong", [0], "ழ sounded like ல"))
        self.assertEqual(self.ask("/api/mark", {"id": 18, "mark": "right", "words": [0]})[1]["words"], [])
        for bad in ({"mark": "x"}, {"mark": "wrong", "words": [99]}, {"mark": "wrong", "words": [True]}, {"mark": "right", "note": 3}):
            self.assertEqual(self.ask("/api/mark", {"id": 18, **bad})[0], 400)

    def test_marks_made_at_the_same_time_are_all_kept(self):
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda i: self.ask("/api/mark", {"id": i, "mark": "right"}), range(1, 31)))
        self.assertEqual(sum(bool(l["result"]) for l in self.ask("/api/state")[1]["lines"]), 30)

    def test_computer_check_comes_after_the_ear(self):
        self.assertEqual(self.ask("/api/listen", {"id": 1})[0], 409)
        self.ask("/api/mark", {"id": 1, "mark": "wrong"})
        self.assertEqual(self.ask("/api/listen", {"id": 1})[1]["kind"], "not_played")
        self.ask("/api/speak", {"id": 1})
        self.assertTrue(self.ask("/api/listen", {"id": 1})[1]["heard"]["same"])
        self.assertIn(b"RIFF", self.fake.seen[-1][1])
        self.fake.heard = "வேற வரி"
        self.assertFalse(self.ask("/api/listen", {"id": 1})[1]["heard"]["same"])

    def test_unreleased_model_is_never_named_and_starts_a_new_score(self):
        self.ask("/api/mark", {"id": 1, "mark": "right"})
        self.env(TTS_MODEL="hidden-model", TTS_SPEAKER="hidden-voice")
        state = self.ask("/api/state")[1]
        self.assertEqual((state["voice"], state["lines"][0]["result"]), (server.OTHER_NAME, {}))
        self.fake.fail = [(400, "invalid_request_error")]
        self.assertNotIn("hidden", json.dumps([state, self.ask("/api/speak", {"id": 1})[1]]))
        self.ask("/api/mark", {"id": 1, "mark": "right"})
        self.assertNotIn("hidden", (self.folder / "data/results.json").read_text(encoding="utf-8") + self.printed.getvalue())

    def test_key_is_not_printed_or_saved(self):
        self.env(key="other-secret")
        self.ask("/api/speak", {"id": 1})
        self.env()
        self.fake.fail = [(500, "x"), (400, "x")]
        self.ask("/api/speak", {"id": 1})
        self.ask("/api/speak", {"id": 1})
        self.ask("/api/mark", {"id": 1, "mark": "right"})
        written = b"".join(p.read_bytes() for p in self.folder.rglob("*") if p.is_file() and p.name != ".env")
        for secret in (SECRET, "other-secret"):
            self.assertNotIn(secret, self.printed.getvalue())
            self.assertNotIn(secret.encode(), written)

    def test_other_websites_and_files_are_refused(self):
        self.assertEqual(self.ask("/api/speak", {"id": 1}, {"Origin": "https://example.com"})[0], 403)
        self.assertEqual(self.ask("/api/speak", {"id": 1}, {"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.ask("/api/state", headers={"Host": "example.com"})[0], 403)
        for path in ("/.env", "/server.py", "/audio/../.env", "/audio/..%2F.env"):
            self.assertEqual(json.loads(json.dumps(self.ask(path)[0] if not path.startswith("/audio") else self.raw(path))), 404)

    def raw(self, path):
        try:
            return urllib.request.urlopen(self.base + path).status
        except urllib.error.HTTPError as e:
            return e.code

    def test_comparison_ignores_only_writing_style(self):
        same = lambda a, b: "".join(server.words(a)) == "".join(server.words(b))
        self.assertTrue(same("மொத்தம் ₹1,05,250 ஆகுது.", "மொத்தம் ₹105250 ஆகுது"))
        self.assertTrue(same("Meeting-ஐ postpone பண்ணிடலாமா?", "meeting ஐ postpone பண்ணிடலாமா"))
        self.assertFalse(same("அது புலி இல்ல, புளி.", "அது புளி இல்ல, புளி."))
        self.assertFalse(same("₹42.50", "₹4250"))

    def test_a_number_written_in_words_is_not_called_different(self):
        printed = "மொத்தம் ₹1,05,250 ஆகுது."
        self.assertIs(server.compare(printed, "மொத்தம் ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது ரூபாய் ஆகுது."), None)
        self.assertIs(server.compare(printed, printed), True)
        self.assertIs(server.compare("அது புலி இல்ல, புளி.", "அது புளி இல்ல, புளி."), False)

    def test_a_number_written_as_digits_for_a_word_is_not_called_different(self):
        self.assertIs(server.compare("Traffic-ல மாட்டிக்கிட்டேன், ten minutes ஆகும்.", "Traffic-ல மாட்டிக்கிட்டேன், 10 minutes ஆகும்."), None)

    def test_the_listener_settles_a_number_written_another_way(self):
        same = lambda value, line=1: self.ask("/api/same", {"id": line, "same": value})
        self.assertEqual(same(True)[0], 400)  # the computer has not listened yet
        self.ask("/api/speak", {"id": 1})
        self.ask("/api/mark", {"id": 1, "mark": "wrong", "words": [1]})
        self.fake.heard = "மொத்தம் ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது ரூபாய் ஆகுது."
        self.assertIsNone(self.ask("/api/listen", {"id": 1})[1]["heard"]["same"])
        for bad in (None, 1, "true"):
            self.assertEqual(same(bad)[0], 400)
        for value in (True, False):  # both answers count, and it can be changed
            status, result = same(value)
            self.assertEqual((status, result["heard"]["same"], result["heard"]["text"], result["mark"], result["words"]),
                             (200, value, self.fake.heard, "wrong", [1]))
            self.assertIs(server.App(self.folder / ".env", self.folder).state()["lines"][0]["result"]["heard"]["same"], value)

    def test_the_listener_cannot_overrule_the_computer(self):
        for line, heard in ((21, "அது புளி இல்ல, புளி."), (1, None)):  # one it got wrong, one it wrote exactly
            self.fake.heard = heard
            self.ask("/api/speak", {"id": line})
            self.ask("/api/mark", {"id": line, "mark": "wrong"})
            before = self.ask("/api/listen", {"id": line})[1]["heard"]["same"]
            self.assertIsInstance(before, bool)
            self.assertEqual(self.ask("/api/same", {"id": line, "same": not before})[0], 400)

    def test_there_are_thirty_lines(self):
        self.assertEqual(sorted(self.app.lines), list(range(1, 31)))
        for line in self.app.lines.values():
            self.assertEqual(line.get("wrap", line["text"]).replace("|", ""), line["text"])


if __name__ == "__main__":
    unittest.main()
