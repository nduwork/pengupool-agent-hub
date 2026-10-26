# Machine and workstation scripts

Local machine setup and housekeeping.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-10-04 · session · move-to-data-script

### Task — Script: free the internal drive by moving big folders to DATA

- **Date**: 2026-10-04
- **Asked**: Owner: move repos and other big files to the DATA volume; delete retired repos and throwaway worktrees; keep runners; send Ollama downloads to DATA.
- **Done**: Wrote `~/move-repos-to-data.sh` (dry run by default, `--apply` to act): deletes retired repos and worktrees, moves Ollama models, ComfyUI, `~/Documents/repos` and `~/repos` to `/Volumes/DATA` with symlinks, sets `OLLAMA_MODELS`.
- **Outcome**: DONE · script written and dry-run checked; the owner runs it
- **Evidence**: `~/move-repos-to-data.sh` (outside this repo)
