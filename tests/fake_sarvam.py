"""A made-up Sarvam for testing without a key. It plays a tone, not speech."""
import base64, io, json, math, struct, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def tone(seconds=2.0, rate=24000):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(6000 * math.sin(i * 2 * math.pi * 330 / rate))) for i in range(int(seconds * rate))))
    return out.getvalue()


class Fake(ThreadingHTTPServer):
    """fail = list of (status, code) to answer first; heard = what "speech to text" returns."""
    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.fail, self.heard, self.seen, self.good_key = [], None, [], "test-key"
        self.sound, self.last = base64.b64encode(tone()).decode(), ""
        self.url = f"http://127.0.0.1:{self.server_port}"


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        s, body = self.server, self.rfile.read(int(self.headers["Content-Length"]))
        key = self.headers.get("api-subscription-key", "")
        s.seen.append((self.path, body))
        if s.fail:
            status, code = s.fail.pop(0)
        elif key != s.good_key:
            status, code = 403, "invalid_api_key_error"
        else:
            status = 200
        if status != 200:  # repeats the key and the request on purpose: nothing of it may reach the page
            reply = {"error": {"code": code, "message": f"key {key} request {body[:300]!r}"}}
        elif self.path == "/text-to-speech":
            s.last = json.loads(body)["text"]
            reply = {"request_id": "x", "audios": [s.sound]}
        else:
            reply = {"request_id": "x", "transcript": s.last if s.heard is None else s.heard}
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
