"""Tamil Ear Test: a small local server. Python 3.9+, nothing to install.

    python server.py

The page never sees the Sarvam key. This file reads it from .env, sends it only to Sarvam,
and never prints it, saves it or puts it in an error message.
"""
import base64, hashlib, json, os, re, sys, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SARVAM = "https://api.sarvam.ai"
STT_MODEL = "saaras:v4"
MARKS = ("right", "wrong", "unsure")
PAGES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
# Only released models are named on the page. Anything else gets the general label.
PUBLIC_NAMES = {"bulbul:v4-flash": "Bulbul v4 Flash", "bulbul:v3": "Bulbul v3"}
OTHER_NAME = "Sarvam's latest TTS model"

PROBLEMS = {
    "no_key": (400, "No Sarvam key yet", "Put your key in the .env file next to server.py, save it, then try again."),
    "bad_key": (400, "Sarvam did not accept the key", "Copy the key again into .env, save it, then try again."),
    "no_credits": (400, "The Sarvam credits are used up", "Add credits in Sarvam's billing page. Lines you already played still work."),
    "busy": (503, "Sarvam is busy", "Wait a minute, then try again."),
    "network": (503, "Could not reach Sarvam", "Check the internet connection, then try again."),
    "refused": (502, "Sarvam could not use this request", "Check TTS_MODEL and TTS_SPEAKER in .env. The voice must belong to the model."),
    "empty": (502, "Sarvam sent nothing back for this line", "Try again."),
    "limit": (429, "This run reached its call limit", "Restart the server to go on, or raise MAX_CALLS in .env."),
    "not_played": (409, "Play this line first", "The computer check listens to the same audio you heard."),
}


class Problem(Exception):
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a redirect could carry the key to another address
        return None


def read_env(path):
    """KEY=value lines, read on every call, so a new key works without a restart.
    Only this file counts: a key set elsewhere on the computer is never used by surprise."""
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, eq, value = line.strip().partition("=")
            if eq and not name.startswith("#"):
                values[name.strip()] = value.strip().strip("\"'")
    return values


def words(text):
    """Comparable words: no punctuation, no commas inside numbers, small Latin letters."""
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    return re.sub(r"[^\w\u0B80-\u0BFF.%:/₹½]+|\.(?!\d)", " ", text).split()


def compare(printed, heard):
    """True or False, or None when it cannot be told: a number can be right but written another way, such as in words."""
    if "".join(words(printed)) == "".join(words(heard)):
        return True
    return None if re.search(r"\d", printed + heard) else False


class App:
    def __init__(self, env_file=ROOT / ".env", store=ROOT, sarvam=SARVAM, pause=1.0):
        self.env_file, self.sarvam, self.pause = env_file, sarvam, pause
        self.audio, self.results = store / "audio", store / "data" / "results.json"
        self.lines = {line["id"]: line for line in json.loads((ROOT / "lines.json").read_text(encoding="utf-8"))["lines"]}
        self.opener = urllib.request.build_opener(NoRedirect)
        self.calls, self.lock, self.busy = 0, threading.RLock(), {}

    # settings

    def setting(self, name, default=""):
        return read_env(self.env_file).get(name) or default

    def voice(self):
        return {"model": self.setting("TTS_MODEL", "bulbul:v4-flash"), "speaker": self.setting("TTS_SPEAKER", "gokul_ta_narration"),
                "enable_preprocessing": self.setting("TTS_PREPROCESS", "true").lower() == "true"}

    def voice_id(self):
        """Marks belong to one voice setting: a new model starts a new score."""
        return hashlib.sha256(json.dumps(self.voice(), sort_keys=True).encode()).hexdigest()[:12]

    def clip(self, line):
        return self.audio / (hashlib.sha256((self.voice_id() + line["text"]).encode()).hexdigest()[:24] + ".wav")

    # Sarvam

    def post(self, path, body, content_type):
        key = self.setting("SARVAM_API_KEY")
        if not key:
            raise Problem("no_key")
        if not key.isascii() or not key.isprintable() or " " in key:
            raise Problem("bad_key")
        for attempt in range(3):
            with self.lock:
                if self.calls >= int(self.setting("MAX_CALLS", "120")):
                    raise Problem("limit")
                self.calls += 1
            request = urllib.request.Request(self.sarvam + path, data=body, method="POST",
                                             headers={"api-subscription-key": key, "Content-Type": content_type})
            try:
                with self.opener.open(request, timeout=40) as reply:
                    return json.loads(reply.read())
            except urllib.error.HTTPError as error:
                status = error.code
                try:
                    code = str(json.loads(error.read())["error"]["code"])
                except (ValueError, KeyError, TypeError):
                    code = ""
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                raise Problem("network") from None
            except ValueError:
                raise Problem("empty") from None
            # Only the number is printed: Sarvam's own message can repeat what we sent.
            print(f"Sarvam answered {status} for {path}", flush=True)
            if status in (401, 403):
                raise Problem("bad_key")
            if status == 402 or code == "seat_budget_exhausted_error":
                raise Problem("no_credits")
            if status not in (429, 500, 502, 503):
                raise Problem("refused")
            if attempt < 2:
                time.sleep(self.pause * 2 ** attempt)
        raise Problem("busy")

    def speak(self, line):
        """Returns (file, was it saved already). One line is paid for once, even on a double click."""
        path = self.clip(line)
        with self.lock:
            turn = self.busy.setdefault(path.name, threading.Lock())
        with turn:
            if path.exists():
                return path, True
            reply = self.post("/text-to-speech", json.dumps({
                "text": line["text"], "language_code": "ta-IN", "speech_sample_rate": 24000,
                "output_audio_codec": "wav", **self.voice()}).encode(), "application/json")
            try:
                sound = base64.b64decode(reply["audios"][0])
            except (KeyError, IndexError, TypeError, ValueError):
                raise Problem("empty") from None
            if len(sound) < 100 or sound[:4] != b"RIFF":
                raise Problem("empty")
            self.audio.mkdir(parents=True, exist_ok=True)
            part = path.with_suffix(".part")
            part.write_bytes(sound)
            part.replace(path)
            return path, False

    def listen(self, line):
        """Sends the same audio to Saaras and compares what it heard with the printed line."""
        path = self.clip(line)
        if not path.exists():
            raise Problem("not_played")
        edge = uuid.uuid4().hex
        fields = {"model": STT_MODEL, "language_code": "ta-IN", "mode": "codemix" if line["group"] == "Tanglish" else "transcribe"}
        body = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
        body += (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="line.wav"\r\n'
                 "Content-Type: audio/wav\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{edge}--\r\n".encode()
        heard = str(self.post("/speech-to-text", body, f"multipart/form-data; boundary={edge}").get("transcript") or "").strip()
        if not heard:
            raise Problem("empty")
        return {"text": heard, "same": compare(line["text"], heard)}

    # marks

    def load(self):
        with self.lock:  # never read while the file is being replaced
            return json.loads(self.results.read_text(encoding="utf-8")) if self.results.exists() else {}

    def save(self, line, **change):
        with self.lock:
            everything = self.load()
            voice = everything.setdefault(self.voice_id(), {"voice": self.label(), "lines": {}})
            entry = voice["lines"].setdefault(str(line["id"]), {})
            entry.update(change, at=time.strftime("%Y-%m-%d %H:%M:%S"))
            self.results.parent.mkdir(parents=True, exist_ok=True)
            part = self.results.with_suffix(".part")
            part.write_text(json.dumps(everything, ensure_ascii=False, indent=1), encoding="utf-8")
            part.replace(self.results)
            return entry

    def saved(self, line):
        return self.load().get(self.voice_id(), {}).get("lines", {}).get(str(line["id"]), {})

    def label(self):
        return PUBLIC_NAMES.get(self.voice()["model"], OTHER_NAME)

    def state(self):
        saved = self.load().get(self.voice_id(), {}).get("lines", {})
        return {"voice": self.label(), "has_key": bool(self.setting("SARVAM_API_KEY")),
                "lines": [{k: line[k] for k in ("id", "group", "text", "meaning", "wrap") if k in line} | {
                    "played": self.clip(line).exists(), "result": saved.get(str(line["id"]), {})} for line in self.lines.values()]}

    def answer(self, path, data):
        line = self.lines.get(data.get("id"))
        if not line:
            return 400, {"title": "Unknown line", "help": "Reload the page."}
        if path == "/api/speak":
            clip, saved = self.speak(line)
            return 200, {"audio": f"/audio/{clip.name}", "saved": saved}
        if path == "/api/listen":
            if not self.saved(line).get("mark"):
                return 409, {"title": "Mark the line first", "help": "Your ear decides before you see the computer's answer."}
            return 200, self.save(line, heard=self.listen(line))
        if path == "/api/same":  # the listener settles only what compare() could not tell, and may change their mind
            heard, same = self.saved(line).get("heard"), data.get("same")
            if type(same) is not bool or not heard or not (heard["same"] is None or heard.get("answered")):
                return 400, {"title": "That answer was not saved", "help": "Reload the page and try again."}
            return 200, self.save(line, heard={**heard, "same": same, "answered": True})
        mark, note, tapped = data.get("mark"), data.get("note", ""), data.get("words", [])
        count = len(line["text"].split())
        if mark not in MARKS or not isinstance(note, str) or not isinstance(tapped, list) or any(
                type(i) is not int or not 0 <= i < count for i in tapped):
            return 400, {"title": "That mark was not saved", "help": "Reload the page and try again."}
        return 200, self.save(line, mark=mark, note=note.strip()[:300], words=sorted(set(tapped)) if mark == "wrong" else [])


def handler(app):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, kind="application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", kind if kind == "audio/wav" else kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def ours(self):
            """Other websites open in the same browser must not be able to spend the credits."""
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            return urllib.parse.urlsplit("//" + host).hostname in ("127.0.0.1", "localhost") and origin in (None, "http://" + host)

        def do_GET(self):
            path = urllib.parse.urlsplit(self.path).path
            if not self.ours():
                return self.send(403, {"title": "Not allowed"})
            if path in PAGES:
                name, kind = PAGES[path]
                return self.send(200, (ROOT / "web" / name).read_bytes(), kind)
            if path == "/api/state":
                return self.send(200, app.state())
            if re.fullmatch(r"/audio/[0-9a-f]{24}\.wav", path) and (app.audio / path[7:]).exists():
                return self.send(200, (app.audio / path[7:]).read_bytes(), "audio/wav")
            self.send(404, {"title": "Not found"})

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(size) if 0 <= size <= 10_000 else None  # read first, or Windows drops our answer
            if body is None or not self.ours() or self.headers.get("Content-Type") != "application/json":
                self.close_connection = True
                return self.send(403, {"title": "Not allowed"})
            try:
                data = json.loads(body)
                if self.path not in ("/api/speak", "/api/listen", "/api/mark", "/api/same") or not isinstance(data, dict):
                    return self.send(404, {"title": "Not found"})
                self.send(*app.answer(self.path, data))
            except Problem as problem:
                status, title, help_text = PROBLEMS[problem.kind]
                self.send(status, {"kind": problem.kind, "title": title, "help": help_text})
            except ValueError:
                self.send(400, {"title": "That did not work", "help": "Reload the page and try again."})

        def log_message(self, *args):
            pass

    return Handler


def main():
    app, port = App(), int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    print(f"Tamil Ear Test is on http://localhost:{port}")
    print("Key: " + ("found in .env" if app.setting("SARVAM_API_KEY") else "missing. Copy .env.example to .env and add it."))
    print("Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
