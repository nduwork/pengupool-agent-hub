# Session inputs

Every field below comes from the session before synthesis. None is defaulted from a repository, a
previous episode or the agent's own taste. If a field is missing, ask once and wait.

| Field | What to ask for |
| --- | --- |
| Engine | Which engine, and how the session calls it: an API, a CLI, or a local server. When the session has none, recommend a local one (free, offline, no key) as `voice-passages` says, and ask. For Ollama also its host URL, for Qwen3-TTS its folder |
| Model id | The model id, only if the engine requires one |
| Voice id | The voice to use, or that the session wants an audition first |
| Brief text | The brief text, or the direction the brief must follow |
| Character and audience | Who speaks and who hears it |
| Loudness target | Target integrated loudness for the finished mix |
| True-peak ceiling | The ceiling the finished mix must stay under |
| Sample rate | Output sample rate |
| Channels | Output channel count |
| Output format | Container and codec for the finished mix |
| Duration or word range | Target duration or word range |
| Pace band | The words-per-minute band the finished takes must land in |
| Engine input cap | The longest passage the engine accepts, in words or characters |
| Passage granularity | The longest passage, and any scene boundaries to respect |
| Maximum internal gap | The longest silence a finished passage may contain |
| Takes | How many takes per passage, and the limit before stopping to report |
| Word check | Which installed Whisper models to use: a small one, and a larger one to confirm |
| Paths | Where takes, mix, timeline and report go |
| Hard words | Names and rare terms in the script, so that a misspelling by Whisper is not taken for a wrong word. None is an answer |
| Word times | Whether the session needs a JSON file with the start and end of every word |
| Lip-sync | Whether the mix needs per-frame mouth levels, and at what frame rate |
| Disclosure | The disclosure string to record with the finished mix |

## The one question

When anything above is missing, ask one question that lists only the missing fields, in table order:

"Before I voice this I need: <missing fields>. Please give each one; I will not assume a value."

Do not spread the ask across turns. Do not begin synthesis until every field is answered.

## The rule

A field is never inferred from a similar episode, a default, or the agent's preference. If the
session changes a field after takes exist, say which takes are affected and re-voice them; do not
quietly keep the old value.
