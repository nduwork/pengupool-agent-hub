# One run, from script to finished voice

For an Ollama speech model or Qwen3-TTS. One script does the takes, checks, retakes, joins, mastering and word
times. Run every command from this helper's folder. After every step, ask for the next one
and do only that:

```bash
python3 skills/voice-passages/scripts/voice_run.py status <job.json>
```

It prints one line that starts with `NEXT:`. When it says to stop, wait or ask, do so.

## 1. Check the engine

```bash
python3 skills/voice-passages/scripts/ollama_tts.py check --host <host> --model <model>
ollama show <model>
```

Gate: exit 0. Any other exit: do what `ollama-phonon.md` says for that number and stop. `ollama show`
prints the voice names and the licence; check the licence against the session's use. For Qwen3-TTS, the check, the voices and the
keys `tone` and `pick` are in `qwen-tts.md`, which replaces `ollama-phonon.md` everywhere below.

## 2. Test the scripts

```bash
python3 skills/voice-check/scripts/check_take.py --selftest
python3 skills/voice-mix/scripts/word_times.py --selftest
python3 skills/voice-passages/scripts/voice_run.py --selftest
```

Gate: each prints a line with "selftest" and no line says SKIPPED. They need the `whisper` command
(openai-whisper) and `ffmpeg`. When something is missing, tell the owner; do not install or download it.

## 3. Write job.json

Put it in the session's work folder. Every value comes from the session inputs.

```bash
cp skills/voice-passages/references/job.example.json <job.json>
```

Every `<...>` in the example is a value the session must give; `status` names each one that is still open. Numbers
are written without quotes. Leave `voice` empty until the session has named a voice. The runner names every
missing, misspelt or wrong key.

- `lines` is the ear-ready script from `voice-brief`, word for word. Follow the writing rules in
  the engine's guide.
- `after` is the shortest pause after a line, in seconds. A longer pause the voice made itself stays.
- `max_gap`, `pace` and `channels` are the session's maximum internal gap, pace band and channel count. A take with a
  longer silence fails; a finished file outside the pace band, or outside `seconds` when given, ends with exit 1.
  When the session has no value, propose these, say why, and use them only after its yes:

  | Key | Propose | Why |
  | --- | --- | --- |
  | `max_gap` | 1.5, or the longest `after` inside a passage plus 0.5 if that is more | Voices of this kind paused 0.6 s at most in a typical take and 1.5 s in the longest |
  | `pace` | [140, 200]; for Qwen3-TTS the band in `qwen-tts.md` | For Ollama: most voices of this kind read at 140 to 200 words per minute. The engine has no speed control, so few voices meet a slower band. Do not narrow it from the audition: a full script can come out faster than the audition's few lines |
  | `channels` | 1 | One voice needs one channel. Use 2 only when the place it goes to asks for stereo |

  If a clean take misses one of these, tell the session the measured value and ask; do not widen the limit yourself.
- The word check is for English only. For another language do not use this runner: use `check_take.py --no-words`,
  and a person compares every take with the script.
- `hard_words` lists names and rare terms. `[]` when there are none. Do not list an ordinary word to get a take through:
  a wrong ordinary word is a wrong fact. Exception: a word that sounds exactly like another, such as "hare" and "hair" or
  "plain" and "plane". Whisper may write the other one although the voice is right; then list the script's word.
  A listed ordinary word must still have the same consonants: "horse" for "hare" is FAIL. "hire" for "hare" stays LISTEN, so
  a person must hear it. A listed name may be heard as anything and is always LISTEN.
- Not done by the runner: a finished format other than 16-bit WAV (encode `voice.wav` once, last), and mouth levels for
  lip-sync. `disclosure` is copied into `report.json`.
- Use three takes or more: from three on, each is also compared with the others (not for Qwen3-TTS, where a person picks).
- Set `new_passage` only at a scene change, or to keep a passage well under the engine's limit. One
  request read in one go has no joins to hear.
- `whisper_model` and `confirm_model` must already be installed, usually as `~/.cache/whisper/<name>.pt`.

## 4. Audition, when the session has not fixed a voice

```bash
python3 skills/voice-passages/scripts/voice_run.py audition <job.json>
```

1. List every voice that suits the brief in `voices`; leave out character voices unless one suits.
2. In `report.json`, drop every voice with no clean take, then the voices with the most FAIL and LISTEN.
3. Put at most 4 of the rest in `voices` and run it again; it uses the takes it has. `audition/all.wav` then says each voice's
   number and name before its sample.
4. Send `all.wav` and the single files to the session. Say what was measured (words, faults, pace,
   pitch) and that warmth, age, accent and "does it sound like a person" are for a human ear.

Gate: the session names the voice. Write it into `voice`. Never pick it yourself.

## 5. Record

```bash
python3 skills/voice-passages/scripts/voice_run.py record <job.json>
```

The runner keeps its takes and uses them again, also after a run that was cut off. After a change of `loudness`, `true_peak`,
`rate`, `channels`, `max_gap`, `hard_words`, `after` or `disclosure`, `record` redoes only the later steps with the same reading.
So one `out` gives one reading. For a new text, voice or tone, or when the session refuses a place it heard, set another `out` and
run `status`: that makes new takes, and the finished recording stays. To move a recording, move the folder, then change `out`.

| Exit | Meaning | Do |
| --- | --- | --- |
| 0 | Done, every check clean | Go to step 6 |
| 1 | A passage failed every take, one word keeps failing, or the finished file missed a target | Run `status` and do what it says. For a missed pace or a word that keeps failing it says to ask the session, not to record again |
| 2 | Bad job, a tool that is missing or failed, or Ollama not reachable | Read the printed line; ask the session or the owner for what is missing |
| 3 | Done, but `listen` in `report.json` is not empty | Send the listed places to the session; not finished until a person has heard them |
| 4 to 10 | The engine | Run `status`; `ollama-phonon.md` or `qwen-tts.md` explains the number. The takes made so far are kept |

## 6. Hand over

- `voice.wav`: the finished mix. `words.json`: `[{"word", "start", "end"}]` in seconds, every script
  word in order. `report.json`: every take with its verdict, the take used, loudness and true peak.
- Word times come from Whisper: exact at a pause, and within about a tenth of a second inside running
  speech. Tell whoever times pictures to them.
  `word-time` under `listen` in `report.json` is a line without the pause asked before it: hear where its first word really starts
  before a picture is cut there.
- Say how many takes each passage needed, and list each LISTEN with its time.
