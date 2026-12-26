#!/usr/bin/env python3
"""Check and call Qwen3-TTS CustomVoice through mlx-audio, from the folder where the user installed it. Never installs or downloads.

  qwen_tts.py check --folder DIR --model NAME [--voice V]
  qwen_tts.py speak --folder DIR --model NAME --voice V [--tone "..."] --text-file F --out O
  qwen_tts.py --selftest      (a stand-in for the engine; never touches a real one)
DIR holds venv/ (Python with mlx-audio) and NAME/ (the weights); references/qwen-tts.md says how the user makes them.
Exit: 0 ok, 2 the output cannot be written, 3 no engine in DIR, 4 weights missing, 5 not a CustomVoice model, 6 unknown voice, 7 text too long, 8 bad audio,
9 the engine failed, 10 timed out.
"""
import argparse, json, os, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ollama_tts import MAX_CHARS, die  # noqa: E402

GUIDE = "The user installs it as references/qwen-tts.md says"


def python_of(folder):
    return os.path.join(folder, "venv", "bin", "python")


def check(folder, model, voice=None):
    weights = os.path.join(folder, model)
    if not os.path.exists(python_of(folder)):
        die(3, f"There is no {python_of(folder)}. {GUIDE}.")
    try:
        with open(os.path.join(weights, "config.json"), encoding="utf-8") as f:
            config = json.load(f)
        there = True
    except OSError:
        there = False
    except ValueError:
        there, config = True, None
    if not there or not all(os.path.exists(os.path.join(weights, n)) for n in ("model.safetensors", "speech_tokenizer/model.safetensors")):
        die(4, f"The weights in {weights} are missing or not complete. {GUIDE}.")
    try:
        kind, voices = config["tts_model_type"], list(map(str, config["talker_config"]["spk_id"]))
    except (KeyError, TypeError):
        kind = None
    if kind != "custom_voice":
        die(5, f"{os.path.join(weights, 'config.json')} is not that of a Qwen3-TTS CustomVoice model.")
    if voice and voice.lower().replace(" ", "_") not in voices:
        die(6, f"Voice {voice} is not offered by {model}. Offered: {', '.join(voices)}")


def speak(folder, model, voice, text, out, tone=""):
    if len(text) > MAX_CHARS:
        die(7, f"Passage is {len(text)} characters; the limit is {MAX_CHARS}. Split it in voice-passages.")
    if os.path.isdir(out):
        die(2, f"{out} is a folder; give the name of a WAV file.")
    check(folder, model, voice)
    side = f"{out}.part"  # what is in `out` stays until there is a new take
    most = min(8192, 100 + 4 * len(text))  # 12.5 steps make a second; twice the slowest reading measured, so that a take that never ends does end
    ask = {"weights": os.path.join(folder, model), "voice": voice.lower().replace(" ", "_"), "text": text, "tone": tone, "most": most, "out": os.path.abspath(side)}
    env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HOME=os.path.join(folder, "cache"))
    try:
        if os.path.exists(side):
            os.remove(side)
        open(side, "wb").close()  # a place that cannot be written is found before the model loads
        # ponytail: loads the model for every take, a few seconds each; keep one process open if that ever matters
        try:
            r = subprocess.run([python_of(folder), "-I", "-B", os.path.abspath(__file__), "worker"], input=json.dumps(ask), capture_output=True, encoding="utf-8", errors="replace", env=env, timeout=120 + most / 4)
        except OSError as e:
            die(3, f"{python_of(folder)} does not start: {e}. {GUIDE}.")
        if r.returncode:
            die(9, f"Qwen3-TTS failed ({r.returncode}): {' '.join(r.stderr.split())[-300:]}")
        try:
            with wave.open(side) as w:
                empty = not w.getnframes()
        except (OSError, EOFError, wave.Error):
            empty = True
        if empty:
            die(8, "Qwen3-TTS made no sound.")
        os.replace(side, out)
    except subprocess.TimeoutExpired:
        die(10, f"Qwen3-TTS did not finish within {120 + most // 4} s. Run it again, or split the passage.")
    except OSError as e:
        die(2, f"{out} cannot be written: {e}")
    finally:
        if os.path.isfile(side):
            os.remove(side)


def worker():
    """Runs in the user's venv: one request on stdin, one WAV file."""
    import mlx.core as mx, numpy as np
    from pathlib import Path
    from mlx_audio.tts.utils import load
    ask = json.load(sys.stdin)
    mx.random.seed(int.from_bytes(os.urandom(4), "big"))
    model = load(Path(ask["weights"]))
    sound = [np.array(r.audio, dtype=np.float32).ravel() for r in model.generate_custom_voice(
        text=ask["text"], speaker=ask["voice"], language="english", instruct=ask["tone"] or None, max_tokens=ask["most"])]
    with wave.open(ask["out"], "wb") as w:
        w.setparams((1, 2, model.sample_rate, 0, "NONE", ""))
        w.writeframes((np.clip(np.concatenate(sound or [np.zeros(0)]), -1, 1) * 32767).astype("<i2").tobytes())


def selftest():
    def code(fn, *a):
        err, sys.stderr = sys.stderr, open(os.devnull, "w")
        try:
            fn(*a); return 0
        except SystemExit as e:
            return e.code
        finally:
            sys.stderr.close()
            sys.stderr = err

    def put(name, text):
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(text)

    def engine(does):
        put("venv/bin/python", f"#!{sys.executable}\nimport json, os, sys, time, wave\nask = json.load(sys.stdin)\n"
            f"def save(n):\n    with wave.open(ask['out'], 'wb') as w:\n        w.setparams((1, 2, 24000, 0, 'NONE', '')); w.writeframes(bytes(2 * n))\n{does}\n")
        os.chmod(python_of(d), 0o755)
    with tempfile.TemporaryDirectory() as d:
        out, config = os.path.join(d, "t.wav"), {"tts_model_type": "custom_voice", "talker_config": {"spk_id": {"ryan": 1, "ono_anna": 2}}}
        assert code(check, d, "q") == 3
        engine(f"json.dump([ask, sys.argv[1:], [os.environ.get(k) for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE')]], open({os.path.join(d, 'asked')!r}, 'w')); save(9)")
        put("q/config.json", json.dumps(config)), put("q/model.safetensors", "")
        assert code(check, d, "q") == 4  # half of a download
        put("q/speech_tokenizer/model.safetensors", "")
        os.remove(os.path.join(d, "q/config.json"))
        assert code(check, d, "q") == 4
        put("q/config.json", json.dumps(config))
        assert code(check, d, "q", "Ryan") == code(check, d, "q", "Ono Anna") == 0 and code(check, d, "q", "Hugh") == 6
        for odd in (dict(config, tts_model_type="base"), dict(config, talker_config=None), {"tts_model_type": "custom_voice", "talker_config": {"spk_id": None}}, {"tts_model_type": "custom_voice"}, {}, [], None, ["x"], "x"):
            put("q/config.json", json.dumps(odd))
            assert code(check, d, "q") == 5, odd
        put("q/config.json", "{")
        assert code(check, d, "q") == 5
        put("q/config.json", json.dumps(config))
        assert code(speak, d, "q", "Ryan", "x" * (MAX_CHARS + 1), out) == 7
        assert code(speak, d, "q", "Ono Anna", "Hello.", out, "Warm.") == 0
        ask, argv, offline = json.load(open(os.path.join(d, "asked")))
        assert (ask["voice"], ask["text"], ask["tone"], argv[-1]) == ("ono_anna", "Hello.", "Warm.", "worker") and offline == ["1", "1"]
        old = open(out, "rb").read()
        assert old[:4] == b"RIFF" and code(speak, d, "q", "Ryan", "Hello.", d) == 2
        for does, want in (("pass", 8), ("save(0)", 8), ("sys.exit('no memory')", 9), ("sys.stderr.buffer.write(bytes([255])); sys.exit(1)", 9)):
            engine(does)
            assert code(speak, d, "q", "Ryan", "Hello.", out) == want and open(out, "rb").read() == old and not os.path.exists(f"{out}.part"), does
        engine("save(7)")
        put("other", "mine")
        os.symlink(os.path.join(d, "other"), f"{out}.part")
        assert code(speak, d, "q", "Ryan", "Hello.", out) == 0 and open(out, "rb").read() != old and open(os.path.join(d, "other")).read() == "mine"  # a new take replaces the old one, and only that
        old = open(out, "rb").read()
        assert code(speak, d, "q", "Ryan", "Hello.", os.path.join(d, "none", "t.wav")) == 2
        os.mkdir(f"{out}.part")
        assert code(speak, d, "q", "Ryan", "Hello.", out) == 2 and open(out, "rb").read() == old
        os.rmdir(f"{out}.part")
        os.chmod(python_of(d), 0o644)
        assert code(speak, d, "q", "Ryan", "Hello.", out) == 3
        run = subprocess.run

        def slow(*a, **k):
            assert k["timeout"] == 120 + (100 + 4 * len("Hello.")) / 4
            return run(*a, **dict(k, timeout=0.2))
        engine("time.sleep(5)")
        subprocess.run = slow
        try:
            assert code(speak, d, "q", "Ryan", "Hello.", out) == 10
        finally:
            subprocess.run = run
    print("qwen_tts selftest: a missing engine, half a download, a wrong model or voice, silence, a failure and a hang each end with their own number")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        sys.exit(worker())
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=("check", "speak"))
    for name in ("folder", "model"):
        p.add_argument(f"--{name}", required=True)
    for name in ("voice", "tone", "text-file", "out"):
        p.add_argument(f"--{name}", default="")
    a = p.parse_args()
    if a.do == "check":
        check(a.folder, a.model, a.voice)
    else:
        if not (a.voice and a.text_file and a.out):
            p.error("speak needs --voice, --text-file and --out")
        speak(a.folder, a.model, a.voice, open(a.text_file, encoding="utf-8").read().strip(), a.out, a.tone)
    print("ok")
