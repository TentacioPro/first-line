"""sevieval, the Tamil Ear Test: shows the report and checks your own line. Python 3.9+, nothing to install.

    python server.py

It serves docs/ on this computer only. The Sarvam key stays in .env and never reaches the page.
"""
import json, os, re, secrets, sys, threading, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from checker.judge import english_words
from checker.sarvam import PROBLEMS, Problem, Sarvam

ROOT = Path(__file__).resolve().parent
# Only these files and docs/audio are served. The types are written out because Windows can guess them wrong.
PAGES = {"/": "index.html", "/index.html": "index.html", "/try.html": "try.html", "/style.css": "style.css",
         "/app.js": "app.js", "/try.js": "try.js", "/data.json": "data.json"}
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".wav": "audio/wav", ".mp3": "audio/mpeg"}
LONGEST, BIGGEST, CLIPS = 200, 10_000, 20  # letters in a line, bytes in a request, clips kept in memory

NOT_FOUND = 404, {"title": "Not found", "help": "Go back to the first page."}
NOT_ALLOWED = 403, {"title": "Not allowed", "help": "Open the page from the address that server.py printed."}
TOO_BIG = 413, {"title": "That is too long", "help": f"Use at most {LONGEST} letters."}
BAD_LINE = 400, {"title": "Type one line first", "help": f"It can have 1 to {LONGEST} letters."}
RUNNING = 429, {"title": "Another line is being checked", "help": "Wait until it is done, then try again."}
BROKEN = 500, {"title": "That did not work", "help": "Try again. If it keeps happening, restart server.py."}


def one_line(text):
    return " ".join(text.split())


class App:
    def __init__(self, sarvam=None, site=ROOT / "docs"):
        self.sarvam, self.site = sarvam or Sarvam(), Path(site)
        self.clips, self.running = {}, threading.Lock()

    def ready(self):
        return bool(self.sarvam.setting("SARVAM_API_KEY") and self.sarvam.setting("BETA_MODEL"))

    def keep(self, wav):
        name = f"/try/{secrets.token_hex(12)}.wav"
        self.clips[name] = wav
        while len(self.clips) > CLIPS:
            self.clips.pop(next(iter(self.clips)))  # the oldest one
        return name

    def file(self, path):
        """(bytes, type) of a public file, or None."""
        if path in self.clips:
            return self.clips[path], TYPES[".wav"]
        name = PAGES.get(path) or (path[1:] if re.fullmatch(r"/audio/[A-Za-z0-9_-]+\.(?:wav|mp3)", path) else None)
        if not name or not (self.site / name).is_file():
            return None
        return (self.site / name).read_bytes(), TYPES[Path(name).suffix]

    def check(self, data):
        text = data.get("text") if isinstance(data, dict) else None
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= LONGEST or re.search("[\ud800-\udfff]", text):
            return BAD_LINE
        if not self.running.acquire(blocking=False):
            return RUNNING
        try:
            return 200, self.listen(one_line(text))
        finally:
            self.running.release()

    def listen(self, text):
        """Says the line, writes down what was said, then does the same with the line in spoken Tamil words."""
        with ThreadPoolExecutor(3) as pool:
            rewriting = pool.submit(self.sarvam.rewrite, text)
            sound = self.sarvam.speak(text)
            heard = pool.submit(self.sarvam.write_down, sound)
            tidy = pool.submit(self.sarvam.write_down, sound, "transcribe")
            better, better_sound = one_line(rewriting.result()), None
            if better and better.strip("\"“”") != text.strip("\"“”"):
                better_sound = self.sarvam.speak(better)
                better_heard = self.sarvam.write_down(better_sound)
            heard, tidy = heard.result(), tidy.result()
        return {"audio": self.keep(sound), "heard": heard, "tidy": tidy, "english": english_words(heard),
                "fix": {"text": better, "audio": self.keep(better_sound), "heard": better_heard} if better_sound else None}


def handler(app):
    class Handler(BaseHTTPRequestHandler):
        timeout = 30  # a visitor that stops talking does not hold a thread forever

        def ours(self):
            """Other websites open in the same browser must not be able to spend the credits."""
            host, origin = self.headers.get("Host", ""), self.headers.get("Origin")
            return re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", host) and origin in (None, "http://" + host)

        def body(self):
            """Always read it, even to refuse it, or Windows drops our answer. Too big gives None."""
            size = self.headers.get("Content-Length", "")
            size = int(size) if re.fullmatch(r"[0-9]{1,9}", size) else 0
            if size <= BIGGEST:
                return self.rfile.read(size)
            for start in range(0, min(size, 2_000_000), BIGGEST):
                self.rfile.read(min(size - start, BIGGEST))
            return None

        def get(self):
            path = self.path.partition("?")[0]
            if not self.ours():
                return NOT_ALLOWED
            if path == "/api/check-ready":
                return 200, {"ready": app.ready()}
            found = app.file(path)
            return (200, *found) if found else NOT_FOUND

        def post(self):
            body = self.body()
            if not self.ours() or self.headers.get_content_type() != "application/json":
                return NOT_ALLOWED
            if self.path != "/api/check":
                return NOT_FOUND
            if body is None:
                return TOO_BIG
            try:
                data = json.loads(body)
            except (ValueError, RecursionError):
                return BAD_LINE
            return app.check(data)

        def answer(self, work):
            try:
                status, body, *kind = work()
            except Problem as problem:
                status, title, help_text = PROBLEMS[problem.kind]
                body, kind = {"title": title, "help": help_text}, []
            except ConnectionError:  # the visitor left
                return
            except Exception as error:  # only its type: the message could repeat a setting
                print(f"Something went wrong: {type(error).__name__}", flush=True)
                (status, body), kind = BROKEN, []
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode(errors="replace")
            try:
                self.send_response(status)
                self.send_header("Content-Type", kind[0] if kind else TYPES[".json"])
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy",
                                 "default-src 'self'; img-src data:; media-src 'self'; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)
            except ConnectionError:
                pass

        def do_GET(self):
            self.answer(self.get)

        def do_POST(self):
            self.answer(self.post)

        def log_message(self, *args):
            pass

    return Handler


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # on Windows this would let two servers share one address


def main():
    app, port = App(), int(os.environ.get("PORT", "8765"))
    try:
        server = Server(("127.0.0.1", port), handler(app))
    except OSError:
        return f"Port {port} is in use. Close the other server first."
    print(f"sevieval is on http://127.0.0.1:{port}")
    print("Try your own line: " + ("ready." if app.ready() else "off. Put SARVAM_API_KEY and BETA_MODEL in .env to use it."))
    print("Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
