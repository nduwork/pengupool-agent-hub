# Breaking-sound classes

Each class below reads as "broken" to a listener. Test for the mechanism, not for an engine's
opinion. These are classes and tests only; the repair is chosen in `voice-repair`.

| Class | Mechanism | Cheapest test |
| --- | --- | --- |
| Join click | A waveform discontinuity at a splice, or a step in level or phase. | Zoom the waveform at the join; a click is a single-sample spike or a step. Listen once at the join. |
| Clipped first or last sample | A trim or a synthesis edge cuts a phoneme at a non-zero sample. | Zoom both edges; speech that starts or ends off zero, with the word cut, is clipped. |
| Time-stretch smear | Grain or phase processing smears consonants and adds warble. | Compare one stretched word with the original; listen for softened or doubled consonants. |
| Sibilance | Sustained "s" or "sh" energy well above the neighbouring vowel. | Spectrogram burst at the consonant; compare the sibilant peak with the vowel level. |
| Plosive | A low-frequency burst from a "p", "b" or "t" close to the microphone. | Low-band level spike at the consonant; listen for a thump. |
| DC offset | The waveform's mean sits away from zero, costing headroom and clicking at cuts. | Measure the take's mean; a non-zero mean before processing is the sign. |
| Level jump | Adjacent passages sit at different loudness because gains were set per take. | Measure integrated loudness per passage; a step appears at the join. |
| Sample-rate mismatch | A wrong rate at export, or a rate converted twice. | Compare the declared rates of take and mix; listen for shifted pitch or aliasing. |
| Codec damage | Lossy encoding adds pre-echo, warble and lost highs. | Compare the take with one encode of it; damage that follows the codec points to a re-encode. |
| Capped pause | Silence cut to a fixed length leaves a hard edge or clips a breath. | Zoom the pause edges; an edge at a non-zero sample or a cut breath is the sign. |

## What the detector reports

| Hit | Verdict | Meaning |
| --- | --- | --- |
| clipping, dropout, silent | FAIL | Samples at full scale; a hole inside speech; no speech |
| cut-start, cut-end | FAIL | The file starts or ends inside loud sound |
| long-gap | FAIL | A silence longer than the session's maximum internal gap |
| missing-word, extra-word, wrong-word | FAIL | Both Whisper models hear something other than the script. Whisper often leaves out a word said twice, so no extra-word is not proof; see said-twice |
| unclear-word | LISTEN | Only one model heard it wrong, both heard a made-up word that sounds alike, it is a listed hard word, or Whisper is very unsure |
| said-twice, extra-sound | LISTEN | The same sound twice in a row; sound that the other takes do not have |
| hard-start | LISTEN | A first word that should swell, such as "what" or "some", starts at full level: its beginning may be cut |
| level-step, pitch-step | LISTEN | From one point on, the voice is louder, softer, higher or lower than in the other takes |
| strange-sound | LISTEN | A word with a tone unlike the other takes: robot-like, ringing, or another sound |
| short-hole | LISTEN | 40 ms or more of near silence where the other takes speak |
| noise-floor, echo, flat-tops, coarse-steps | LISTEN | The whole file: hum or hiss, a metallic echo, peaks cut flat, too few bits |
| click, noise-burst | LISTEN | A sharp bend or flat noise that is not the start of a "p", "t" or "k" |
| pitch-jump, warble | LISTEN | A leap or a fast wobble in pitch. A creaky or lively human voice sets these off too |
| stretched, repeated | LISTEN | One sound held, or the same sound twice |
| tail-noise | LISTEN | Sound after the last word has died away. The short release of a final "t", "k" or "p" is part of the word and is not reported |

level-step (under 9 dB), pitch-step, strange-sound, short-hole and extra-sound need three or more takes of the same text
in one voice. A fault that all takes share does not show, because the others are the measure.

**Not covered, or only partly.** A person must listen for these:

- words in any language but English: the word check is made for English only;
- robot-like sound: about a third of short pieces (0.15 s) pass unseen, and a voice that is robot-like throughout always does;
- a hole of 80 ms or less with faint noise in it or soft edges: about half pass unseen;
- a cut start of a first word that begins with a vowel or a hard sound such as "p", "t" or "k";
- one short stutter of about 80 ms, or a small click: about half pass unseen;
- a slip in a listed hard word, or one that Whisper spells as no known word: it is LISTEN, not FAIL;
- a listed ordinary word heard as another word with the same consonants ("hire" for "hare"): it is LISTEN. Which words are
  ordinary comes from `/usr/share/dict/words`; without that file a few names count as ordinary, and rarer words as names;
- two misheard words side by side: they are shown as one hit;
- a pause inside a word, a slow fade, a low thump, or a single word in another voice.

A LISTEN kind can be wrong either way: a hit may be natural, and a fault can pass unseen. The detector
does not replace a person hearing the finished file.

A class is a finding only when the test shows it. "It sounds off" is a LISTEN, not a FAIL.
