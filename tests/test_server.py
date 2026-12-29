"""python -m unittest discover tests      (no key and no internet needed)"""
import contextlib, http.client, io, json, sys, tempfile, threading, time, unittest, wave
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import server
from checker.sarvam import PROBLEMS, Sarvam
from fake_sarvam import Fake

SECRET, MODEL = "test-key", "hidden-model"
LINE, SPOKEN = "ரேஷன் கடைல 3½ கிலோ அரிசி வாங்கினேன்.", "ரேஷன் கடைல மூன்றரை கிலோ அரிசி வாங்கினேன்."
POLICY = "default-src 'self'; img-src data:; media-src 'self'; frame-ancestors 'none'"


class ServerTest(unittest.TestCase):
    def setUp(self):
        other = mock.patch.dict("os.environ", {"SARVAM_API_KEY": SECRET, "BETA_MODEL": "from-elsewhere"})
        other.start(); self.addCleanup(other.stop)  # a key set elsewhere on the computer must be ignored
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder, self.site = Path(folder.name), Path(folder.name) / "docs"
        (self.site / "audio").mkdir(parents=True)
        for name in ("index.html", "try.html", "style.css", "app.js", "try.js", "data.json", "notes.txt", ".hidden", "audio/ab12.wav", "audio/.x.wav"):
            (self.site / name).write_text(name, encoding="utf-8")
        self.fake = self.run_server(Fake())
        self.app = server.App(Sarvam(self.folder / ".env", self.fake.url, pause=0), self.site)
        self.web = self.run_server(server.Server(("127.0.0.1", 0), server.handler(self.app)))
        self.host = f"127.0.0.1:{self.web.server_port}"
        self.printed = io.StringIO()
        for stream in (contextlib.redirect_stdout(self.printed), contextlib.redirect_stderr(self.printed)):
            stream.__enter__(); self.addCleanup(stream.__exit__, None, None, None)
        self.env()

    def run_server(self, s):
        threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        return s

    def env(self, key=SECRET, model=MODEL, **more):
        lines = {"SARVAM_API_KEY": key, "BETA_MODEL": model, **more}
        (self.folder / ".env").write_text("\n".join(f"{k}={v}" for k, v in lines.items()), encoding="utf-8")

    def ask(self, path, body=None, headers=None, method=None):
        """Sends the path exactly as written. Nothing secret may come back, whatever was asked."""
        connection = http.client.HTTPConnection(self.host, timeout=10)
        try:
            connection.request(method or ("GET" if body is None else "POST"), path, body, headers or {})
            reply = connection.getresponse()
            self.headers, content = reply.headers, reply.read()
        finally:
            connection.close()
        for secret in (SECRET, MODEL, "from-elsewhere"):
            self.assertNotIn(secret.encode(), content)
        return reply.status, content

    def check(self, text=LINE, **headers):
        status, content = self.ask("/api/check", json.dumps({"text": text}).encode(), {"Content-Type": "application/json", **headers})
        answer = json.loads(content)
        if status != 200:
            self.assertEqual(set(answer), {"title", "help"})
            self.assertTrue(answer["title"] and answer["help"])
        return status, answer

    def calls(self):
        return sorted(path for path, _ in self.fake.seen)

    # the site

    def test_serves_the_site_with_the_right_types(self):
        for path, name, kind in (("/", "index.html", "text/html; charset=utf-8"), ("/index.html", "index.html", "text/html; charset=utf-8"),
                                 ("/try.html?x=1", "try.html", "text/html; charset=utf-8"), ("/style.css", "style.css", "text/css; charset=utf-8"),
                                 ("/app.js", "app.js", "text/javascript; charset=utf-8"), ("/try.js", "try.js", "text/javascript; charset=utf-8"),
                                 ("/data.json", "data.json", "application/json; charset=utf-8"), ("/audio/ab12.wav", "audio/ab12.wav", "audio/wav")):
            self.assertEqual(self.ask(path), (200, name.encode()), path)
            self.assertEqual(self.headers["Content-Type"], kind)
            self.assertEqual((self.headers["Cache-Control"], self.headers["X-Content-Type-Options"], self.headers["Content-Security-Policy"]),
                             ("no-store", "nosniff", POLICY))

    def test_serves_nothing_else(self):
        for path in ("/.env", "/server.py", "/notes.txt", "/.hidden", "/docs/index.html", "/audio", "/audio/", "/audio/.x.wav", "/audio/none.wav",
                     "/../.env", "/audio/../../.env", "/audio/..%2F..%2F.env", "/audio/..\\..\\.env", "/%2e%2e/.env", "//index.html/..", "//[",
                     "/audio/ab12.wav/", "/audio/ab12.wav%00", "/try/", "/try/../.env", "/try/none.wav", "/api/check", "/api/state", "/lines.json",
                     "http://127.0.0.1/.env"):
            status, content = self.ask(path)
            self.assertEqual((status, set(json.loads(content))), (404, {"title", "help"}), path)
            self.assertEqual(self.headers["X-Content-Type-Options"], "nosniff")
        (self.site / "index.html").unlink()
        self.assertEqual(self.ask("/")[0], 404)

    # who may ask

    def test_other_websites_are_refused(self):
        for headers in ({"Origin": "https://example.com"}, {"Origin": "null"}, {"Origin": "http://127.0.0.1:1"}, {"Host": "example.com"},
                        {"Host": "127.0.0.1.example.com"}, {"Host": "127.0.0.1@example.com"}, {"Host": "["}, {"Host": ""},
                        {"Host": "example.com", "Origin": "http://example.com"}):
            self.assertEqual(self.check(**headers)[0], 403, headers)
            self.assertEqual(self.ask("/api/check-ready", headers=headers)[0], 403, headers)
        self.assertEqual(self.fake.seen, [])
        self.assertEqual(self.check(Origin="http://" + self.host)[0], 200)
        name = self.host.replace("127.0.0.1", "localhost")
        self.assertEqual(self.check(Host=name, Origin="http://" + name)[0], 200)

    def test_only_json_is_accepted(self):
        body = json.dumps({"text": LINE}).encode()
        for kind in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data", "text/plain; application/json", ""):
            self.assertEqual(self.ask("/api/check", body, {"Content-Type": kind})[0], 403, kind)
        self.assertEqual(self.ask("/api/check", body)[0], 403)
        self.assertEqual(self.fake.seen, [])
        self.assertEqual(self.ask("/api/check", body, {"Content-Type": "application/json; charset=utf-8"})[0], 200)

    def test_big_requests_are_read_and_refused(self):
        for size in (server.BIGGEST + 1, 1_000_000):
            status, content = self.ask("/api/check", b" " * size, {"Content-Type": "application/json"})
            self.assertEqual((status, set(json.loads(content))), (413, {"title", "help"}))
        self.assertEqual(self.ask("/api/check", b" " * 1_000_000, {"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.ask("/api/other", b"{}", {"Content-Type": "application/json"})[0], 404)
        self.assertEqual(self.fake.seen, [])

    def test_only_a_line_is_accepted(self):
        for bad in (b"", b"{", b"[]", b"null", b'"x"', b"{}", b"\xff\xfe\xff", b"[" * 9000, b'{"text": 3}', b'{"text": null}', b'{"text": ["x"]}',
                    b'{"text": "  \\n "}', b'{"text": "\\ud800"}', json.dumps({"text": "அ" * 201}).encode()):
            status, content = self.ask("/api/check", bad, {"Content-Type": "application/json"})
            self.assertEqual((status, set(json.loads(content))), (400, {"title", "help"}), bad[:40])
        self.assertEqual(self.fake.seen, [])
        self.assertEqual(self.check("  " + "அ" * 200 + "\n")[0], 200)

    # the check

    def test_ready_needs_a_key_and_a_model(self):
        for key, model, ready in ((SECRET, MODEL, True), ("", MODEL, False), (SECRET, "", False)):
            self.env(key, model)
            self.assertEqual(json.loads(self.ask("/api/check-ready")[1]), {"ready": ready})
        (self.folder / ".env").unlink()
        self.assertEqual(json.loads(self.ask("/api/check-ready")[1]), {"ready": False})
        self.assertEqual(self.fake.seen, [])

    def test_checks_a_line_and_its_fix(self):
        self.fake.heard = {LINE: "ரேஷன் கடைல த்ரீ கிலோ அரிசி வாங்கினேன்."}
        self.fake.tidy = LINE
        self.fake.rewrite = {LINE: SPOKEN}
        status, answer = self.check(f"  {LINE}\n")
        self.assertEqual((status, set(answer)), (200, {"audio", "heard", "tidy", "english", "fix"}))
        self.assertEqual((answer["heard"], answer["tidy"], answer["english"]), (self.fake.heard[LINE], LINE, ["three"]))
        self.assertEqual((set(answer["fix"]), answer["fix"]["text"], answer["fix"]["heard"]), ({"text", "audio", "heard"}, SPOKEN, SPOKEN))
        self.assertEqual(self.calls(), ["/speech-to-text"] * 3 + ["/text-to-speech"] * 2 + ["/v1/chat/completions"])
        for path, line in ((answer["audio"], LINE), (answer["fix"]["audio"], SPOKEN)):
            self.assertRegex(path, r"^/try/[0-9a-f]{24}\.wav$")
            status, wav = self.ask(path)
            self.assertEqual((status, self.headers["Content-Type"], self.headers["Cache-Control"]), (200, "audio/wav", "no-store"))
            self.assertIn(line.encode(), wav)
            with wave.open(io.BytesIO(wav)) as sound:
                self.assertGreater(sound.getnframes(), 0)
        spoken = [json.loads(body) for path, body in self.fake.seen if path == "/text-to-speech"]
        self.assertEqual([(s["text"], s["model"]) for s in spoken], [(LINE, MODEL), (SPOKEN, MODEL)])

    def test_no_fix_when_the_line_stays_the_same(self):
        for same in (None, f" {LINE} ", f"“{LINE}”"):
            self.fake.rewrite, self.fake.seen[:] = same, []
            status, answer = self.check()
            self.assertEqual((status, answer["fix"], answer["english"]), (200, None, []))
            self.assertEqual(len(self.fake.seen), 4)

    def test_feeling_tags_are_let_through(self):
        line = "<angry> எங்க போன? </angry>"
        self.assertEqual(self.check(line)[0], 200)
        self.assertEqual([json.loads(body)["text"] for path, body in self.fake.seen if path == "/text-to-speech"], [line])

    def test_calls_that_can_run_together_do(self):
        start, listening = threading.Barrier(2, timeout=5), threading.Barrier(2, timeout=5)

        class Together:  # each pair waits for its partner, so one at a time would break the barrier
            def speak(self, text, voice="beta"):
                if text == LINE:
                    start.wait()
                return text.encode()

            def rewrite(self, text):
                start.wait()
                return SPOKEN

            def write_down(self, wav, mode="verbatim"):
                if wav == LINE.encode():
                    listening.wait()
                return mode

        self.app.sarvam = Together()
        status, answer = self.check()
        self.assertEqual((status, answer["heard"], answer["tidy"], answer["fix"]["heard"]), (200, "verbatim", "transcribe", "verbatim"))

    def test_one_check_at_a_time(self):
        self.fake.hold.clear(); self.addCleanup(self.fake.hold.set)
        first = []
        thread = threading.Thread(target=lambda: first.append(self.check()[0])); thread.start()
        end = time.monotonic() + 5
        while not self.fake.seen and time.monotonic() < end:
            time.sleep(0.005)
        self.assertEqual(self.check(), (429, server.RUNNING[1]))
        self.assertEqual(self.ask("/")[0], 200)  # the page still works meanwhile
        self.fake.hold.set(); thread.join(10)
        self.assertEqual((first, len(self.fake.seen)), ([200], 4))
        self.fake.fail = [(400, "x")] * 2
        self.assertEqual(self.check()[0], 502)
        self.assertEqual(self.check()[0], 200)  # a failed check does not block the next one

    def test_keeps_only_the_last_clips(self):
        self.fake.rewrite = SPOKEN
        paths = []
        for _ in range(11):
            answer = self.check()[1]
            paths += [answer["audio"], answer["fix"]["audio"]]
        self.assertEqual([self.ask(path)[0] for path in paths], [404] * 2 + [200] * 20)
        self.assertEqual([p.name for p in self.folder.rglob("*.wav") if p.name not in ("ab12.wav", ".x.wav")], [])  # memory only

    # when it goes wrong

    def test_each_problem_has_its_own_message(self):
        def problem(kind):
            status, title, help_text = PROBLEMS[kind]
            self.assertEqual(self.check(), (status, {"title": title, "help": help_text}), kind)
        self.env(key=""); problem("no_key")
        self.env(model=""); problem("no_model")
        self.env(key="other"); problem("bad_key")
        self.env(key="கீ"); problem("bad_key")
        self.env(MAX_CALLS=1); self.app.sarvam.calls = 1; problem("limit")
        self.env()
        for fail, kind in (((402, "insufficient_quota_error"), "no_credits"), ((429, "seat_budget_exhausted_error"), "no_credits"),
                           ((400, "invalid_request_error"), "refused")):
            self.fake.fail = [fail] * 2
            problem(kind)
            self.fake.fail = []
        self.fake.sound = ""; problem("empty")
        self.fake.sound, self.fake.heard = None, ""; problem("empty")
        self.fake.heard = None
        self.app.sarvam.base = "http://127.0.0.1:9"; problem("network")
        self.assertEqual(self.app.clips, {})

    def test_secrets_are_not_printed(self):
        self.env(key="other-secret")
        self.check()
        self.env()
        self.fake.fail = [(500, "x"), (400, "x")]
        self.check()
        for message in (f"Invalid header value {SECRET}", MODEL):  # a mistake in the code must not leak them either
            with mock.patch.object(self.app.sarvam, "speak", side_effect=ValueError(message)):
                self.assertEqual(self.check(), server.BROKEN)
        self.assertIn("ValueError", self.printed.getvalue())
        for secret in (SECRET, "other-secret", MODEL):
            self.assertNotIn(secret, self.printed.getvalue())

    def test_a_visitor_who_leaves_makes_no_noise(self):
        connection = http.client.HTTPConnection(self.host, timeout=5)
        self.fake.hold.clear(); self.addCleanup(self.fake.hold.set)
        connection.request("POST", "/api/check", json.dumps({"text": LINE}).encode(), {"Content-Type": "application/json"})
        connection.close()
        self.fake.hold.set()
        end = time.monotonic() + 5
        while (self.app.running.locked() or not self.app.clips) and time.monotonic() < end:
            time.sleep(0.005)
        self.assertEqual(self.check()[0], 200)
        self.assertNotIn("Traceback", self.printed.getvalue())

    def test_start_message(self):
        with mock.patch.object(server, "Server") as made, mock.patch.dict("os.environ", {"PORT": "8765"}), \
                mock.patch.object(server, "Sarvam", lambda: self.app.sarvam):
            made.return_value.serve_forever.side_effect = KeyboardInterrupt
            self.assertIsNone(server.main())
            self.assertEqual(made.call_args[0][0], ("127.0.0.1", 8765))
            made.side_effect = OSError
            self.assertIn("8765", server.main())
        self.assertIn("http://127.0.0.1:8765", self.printed.getvalue())
        self.assertNotIn(SECRET, self.printed.getvalue())


if __name__ == "__main__":
    unittest.main()
