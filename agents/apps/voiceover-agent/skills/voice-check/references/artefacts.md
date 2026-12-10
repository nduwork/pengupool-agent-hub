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

A class is a finding only when the test shows it. "It sounds off" is a LISTEN, not a FAIL.
