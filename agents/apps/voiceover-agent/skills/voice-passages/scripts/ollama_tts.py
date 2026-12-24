#!/usr/bin/env python3
"""Check and call an Ollama speech model. Never pulls a model; a missing one is an error naming the pull.

  ollama_tts.py check --host URL --model M [--voice V]
  ollama_tts.py speak --host URL --model M --voice V --text-file F --out O
  ollama_tts.py --selftest      (stub server on 127.0.0.1; never touches a real Ollama)
Exit: 0 ok, 3 unreachable, 4 model missing, 5 not a speech model, 6 unknown voice, 7 text too long, 8 bad audio,
9 Ollama answered an HTTP error, 10 timed out.
"""
import argparse, json, socket, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

MAX_CHARS = 4096  # Ollama's per-request input limit for speech
TIMEOUT = 120  # seconds; a long passage can take a while


def die(code, msg):
    print(msg, file=sys.stderr)
    stop = SystemExit(code)
    stop.why = msg  # voice_run.py writes it into its report
    raise stop


def call(host, path, body=None):
    req = urllib.request.Request(host.rstrip("/") + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        die(9, f"Ollama answered HTTP {e.code} for {path}: {e.read()[:300].decode(errors='replace')}")
    except (socket.timeout, urllib.error.URLError) as e:  # before Python 3.10 it is not a TimeoutError
        if isinstance(e, socket.timeout) or isinstance(e.reason, socket.timeout):
            die(10, f"Ollama did not answer {path} within {TIMEOUT} s. Run it again, or split the passage.")
        die(3, f"Ollama is not reachable at {host}. Start Ollama, or give the session's host.")
    except OSError:
        die(3, f"Ollama is not reachable at {host}. Start Ollama, or give the session's host.")


def check(host, model, voice=None):
    names = {m.get("name", "") for m in json.loads(call(host, "/api/tags")).get("models", [])}
    if model not in names and f"{model}:latest" not in names:
        die(4, f"Model {model} is not installed. Run: ollama pull {model}")
    info = json.loads(call(host, "/api/show", {"model": model}))
    if "speech" not in info.get("capabilities", []):
        die(5, f"Model {model} does not report the speech capability; it cannot voice a script.")
    voices = info.get("voices")  # ponytail: shape per Ollama's speech docs; skip the voice check if absent
    if voice and isinstance(voices, list) and voice.lower() not in {str(v).lower() for v in voices}:
        die(6, f"Voice {voice} is not offered by {model}. Offered: {', '.join(map(str, voices))}")


def speak(host, model, voice, text, out):
    if len(text) > MAX_CHARS:
        die(7, f"Passage is {len(text)} characters; the limit is {MAX_CHARS}. Split it in voice-passages.")
    check(host, model, voice)
    audio = call(host, "/v1/audio/speech", {"model": model, "input": text, "voice": voice, "response_format": "wav"})
    if audio[:4] != b"RIFF":
        die(8, "The reply is not a WAV file.")
    open(out, "wb").write(audio)


def selftest():
    state = {"models": ["phonon:latest"], "caps": ["speech"], "status": 200, "audio": b"RIFF....WAVE", "sleep": 0}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def reply(self, body, ctype="application/json"):
            self.send_response(state["status"]); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            self.reply(json.dumps({"models": [{"name": n} for n in state["models"]]}).encode())
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if self.path == "/api/show":
                self.reply(json.dumps({"capabilities": state["caps"], "voices": ["default", "Zoey"]}).encode())
            else:
                time.sleep(state["sleep"])
                self.reply(state["audio"], "audio/wav")

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    host = f"http://127.0.0.1:{srv.server_port}"

    def code(fn, *a):
        try:
            fn(*a); return 0
        except SystemExit as e:
            return e.code

    import os, tempfile
    out = os.path.join(tempfile.mkdtemp(), "t.wav")
    assert code(check, host, "phonon", "zoey") == 0
    assert code(check, host, "other") == 4
    assert code(check, host, "phonon", "nobody") == 6
    state["caps"] = ["completion"]; assert code(check, host, "phonon") == 5
    state["caps"] = ["speech"]
    assert code(speak, host, "phonon", "default", "x" * (MAX_CHARS + 1), out) == 7
    assert code(speak, host, "phonon", "default", "Hello.", out) == 0 and open(out, "rb").read(4) == b"RIFF"
    state["audio"] = b"nope"; assert code(speak, host, "phonon", "default", "Hi.", out) == 8
    state["audio"] = b"RIFF"; state["status"] = 400; assert code(speak, host, "phonon", "default", "Hi.", out) == 9
    state["status"] = 200; state["sleep"] = 1
    global TIMEOUT; TIMEOUT = 0.3
    assert code(speak, host, "phonon", "default", "Hi.", out) == 10
    srv.shutdown(); srv.server_close()
    assert code(check, host, "phonon") == 3
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest(); sys.exit(0)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "speak"])
    ap.add_argument("--host", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--voice"); ap.add_argument("--text-file"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "check":
        check(a.host, a.model, a.voice)
    else:
        if not (a.voice and a.text_file and a.out):
            die(2, "speak needs --voice, --text-file and --out")
        speak(a.host, a.model, a.voice, open(a.text_file, encoding="utf-8").read(), a.out)
    print("ok")
