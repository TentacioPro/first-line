"""Talks to Sarvam. The key comes from .env, goes only to Sarvam, and is never printed or saved."""
import base64, json, threading, time, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.sarvam.ai"
LISTENER = "saaras:v4"
WRITER = "sarvam-105b"

PROBLEMS = {
    "no_key": (400, "No Sarvam key yet", "Copy .env.example to .env, put your key in it, then try again."),
    "no_model": (400, "No beta model set", "Put BETA_MODEL in .env. The name is in Sarvam's client guide."),
    "bad_key": (400, "Sarvam did not accept the key", "Copy the key again into .env, save it, then try again."),
    "no_credits": (400, "The Sarvam credits are used up", "Add credits in Sarvam's billing page."),
    "busy": (503, "Sarvam is busy", "Wait a minute, then try again."),
    "network": (503, "Could not reach Sarvam", "Check the internet connection, then try again."),
    "refused": (502, "Sarvam could not use this request", "Check the model and voice in .env. Your account needs access to the model."),
    "empty": (502, "Sarvam sent nothing back", "Try again."),
    "limit": (429, "This run reached its call limit", "Raise MAX_CALLS in .env, or start again."),
}

REWRITE = """Rewrite this Tamil line so a voice reads it the way people in Tamil Nadu say it.
Write every number, date, time, year, fraction, unit and symbol as spoken Tamil words in Tamil script, joined correctly and with the right ending.
Use ரூபாய் for ₹ and சதவீதம் for %, never an English word for them. Read PIN codes and OTPs one digit at a time.
Change nothing else. Reply with the line only.

"""


class Problem(Exception):
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a redirect could carry the key to another address
        return None


def read_env(path):
    """KEY=value lines, read on every call, so a new key works without a restart."""
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, eq, value = line.strip().partition("=")
            if eq and not name.startswith("#"):
                values[name.strip()] = value.strip().strip("\"'")
    return values


class Sarvam:
    def __init__(self, env_file=ROOT / ".env", base=BASE, pause=1.0):
        self.env_file, self.base, self.pause = Path(env_file), base, pause
        self.opener = urllib.request.build_opener(NoRedirect)
        self.calls, self.lock = 0, threading.Lock()

    def setting(self, name, default=""):
        return read_env(self.env_file).get(name) or default

    def voice(self, which):
        if which == "flash":
            return {"model": "bulbul:v4-flash", "speaker": self.setting("FLASH_SPEAKER", "gokul_ta_narration"), "enable_preprocessing": True}
        model = self.setting("BETA_MODEL")
        if not model:
            raise Problem("no_model")
        return {"model": model, "speaker": self.setting("BETA_SPEAKER", "gokul_ta_narration")}

    def speak(self, text, voice="beta", language="ta-IN", speaker=None):
        """The line as wav bytes."""
        chosen = self.voice(voice) | ({"speaker": speaker} if speaker else {})
        reply = self.post("/text-to-speech", json.dumps({
            "text": text, "language_code": language, "speech_sample_rate": 24000,
            "output_audio_codec": "wav", **chosen}).encode(), "application/json")
        try:
            sound = base64.b64decode(reply["audios"][0])
        except (KeyError, IndexError, TypeError, ValueError):
            raise Problem("empty") from None
        if len(sound) < 100 or sound[:4] != b"RIFF":
            raise Problem("empty")
        return sound

    def write_down(self, wav, mode="verbatim", language="ta-IN"):
        """verbatim: every word as it was said. transcribe: Sarvam's default, which tidies numbers and symbols."""
        edge = uuid.uuid4().hex
        fields = {"model": LISTENER, "language_code": language, "mode": mode}
        body = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
        body += (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="line.wav"\r\n'
                 "Content-Type: audio/wav\r\n\r\n").encode() + wav + f"\r\n--{edge}--\r\n".encode()
        text = str(self.post("/speech-to-text", body, f"multipart/form-data; boundary={edge}").get("transcript") or "").strip()
        if not text:
            raise Problem("empty")
        return text

    def rewrite(self, text):
        """Sarvam 105B writes numbers and symbols the way a Tamil speaker says them."""
        reply = self.post("/v1/chat/completions", json.dumps({
            "model": WRITER, "temperature": 0.1, "reasoning_effort": "low", "max_tokens": 6000,  # it thinks first, so leave room
            "messages": [{"role": "user", "content": REWRITE + text}]}).encode(), "application/json")
        try:
            new = (reply["choices"][0]["message"]["content"] or "").strip()
        except (KeyError, IndexError, TypeError, AttributeError):
            new = ""
        if not new:
            raise Problem("empty")
        return new.splitlines()[-1].strip().strip("\"“”")

    def post(self, path, body, kind):
        key = self.setting("SARVAM_API_KEY")
        if not key:
            raise Problem("no_key")
        if not key.isascii() or not key.isprintable() or " " in key:
            raise Problem("bad_key")
        for attempt in range(4):
            with self.lock:
                if self.calls >= int(self.setting("MAX_CALLS", "1500")):
                    raise Problem("limit")
                self.calls += 1
            request = urllib.request.Request(self.base + path, data=body, method="POST",
                                             headers={"api-subscription-key": key, "Content-Type": kind})
            try:
                with self.opener.open(request, timeout=90) as reply:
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
            if attempt < 3:
                time.sleep(self.pause * 2 ** attempt)
        raise Problem("busy")
