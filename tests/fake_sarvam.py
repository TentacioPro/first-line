"""A made-up Sarvam for testing without a key. It plays a tone, not speech."""
import base64, io, json, math, struct, threading, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def tone(seconds=0.5, rate=24000):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(6000 * math.sin(i * 2 * math.pi * 330 / rate))) for i in range(int(seconds * rate))))
    return out.getvalue()


TONE = tone()


def label(wav, text):
    """Hides the line in an extra part of the wav, which players skip, so the fake can "hear" it again later."""
    line = text.encode()
    part = b"line" + struct.pack("<I", len(line)) + line + b"\0" * (len(line) % 2)
    return b"RIFF" + struct.pack("<I", len(wav) - 8 + len(part)) + wav[8:] + part


def hidden_line(body):
    at = body.rfind(b"line", 0, body.rfind(b"\r\n--"))
    while at >= 0:
        size = int.from_bytes(body[at + 4:at + 8], "little")
        if body[at + 8 + size + size % 2:].startswith(b"\r\n--"):
            return body[at + 8:at + 8 + size].decode()
        at = body.rfind(b"line", 0, at)
    return None


def pick(rule, text):
    """None: the text itself. A string: always that. A dict: {text: answer}, and the text itself when it is not listed."""
    return text if rule is None else rule.get(text, text) if isinstance(rule, dict) else rule


class Fake(ThreadingHTTPServer):
    """What it answers can be changed at any time:
    fail     list of (status, code) to answer first
    heard    speech to text, any mode. None gives back the line that was spoken, or use a string or {spoken: heard}
    tidy     the same for mode "transcribe". None means the same as heard
    rewrite  the chat answer. None gives back the last line of the user message, or use a string or {line: answer}
    sound    base64 wav for every line. None gives a tone that remembers its line
    hold     hold.clear() makes every call wait until hold.set()
    seen     every request, as (path, body)
    """
    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.fail, self.heard, self.tidy, self.rewrite, self.sound = [], None, None, None, None
        self.seen, self.good_key, self.last = [], "test-key", ""
        self.lock, self.hold = threading.Lock(), threading.Event()
        self.hold.set()
        self.url = f"http://127.0.0.1:{self.server_port}"

    def reply(self, path, body):
        if path == "/text-to-speech":
            self.last = json.loads(body)["text"]
            sound = base64.b64encode(label(TONE, self.last)).decode() if self.sound is None else self.sound
            return {"request_id": "x", "audios": [sound]}
        if path == "/speech-to-text":
            spoken = hidden_line(body)
            spoken = self.last if spoken is None else spoken
            tidy = b'name="mode"\r\n\r\ntranscribe\r\n' in body and self.tidy is not None
            return {"request_id": "x", "transcript": pick(self.tidy if tidy else self.heard, spoken)}
        if path == "/v1/chat/completions":
            asked = [m["content"] for m in json.loads(body)["messages"] if m["role"] == "user"][-1]
            return {"choices": [{"message": {"content": pick(self.rewrite, asked.strip().splitlines()[-1])}}]}
        return None


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        s, body = self.server, self.rfile.read(int(self.headers["Content-Length"]))
        key = self.headers.get("api-subscription-key", "")
        with s.lock:  # calls arrive at the same time
            s.seen.append((self.path, body))
            status, code = s.fail.pop(0) if s.fail else (200, "") if key == s.good_key else (403, "invalid_api_key_error")
        s.hold.wait(10)
        reply = s.reply(self.path, body) if status == 200 else None
        if reply is None:  # repeats the key and the request on purpose: nothing of it may reach the page
            status = 404 if status == 200 else status
            reply = {"error": {"code": code, "message": f"key {key} request {body[:300]!r}"}}
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
