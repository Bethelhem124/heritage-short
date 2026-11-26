# Failures
Format: what broke -> what I tried -> what fixed it (or the workaround) -> evidence.

| # | What broke | Tried | Outcome | Evidence |
|---|---|---|---|---|
| 1 | (example) Narration in <language> mispronounced a place name | respelling phonetically; asking a relative to listen | | |
| 2 | (example) Kaggle session timed out mid-batch | save each clip as it finishes; resume by id | | |
| 3 | (example) Character drifted across shots | fixed description + seed; regenerated 3 shots | | |
| 4 | Gemini TTS free tier returned HTTP 429 (quota) after 4 calls while regenerating | Added wait-and-retry, 6 s pacing between calls and automatic switch to another TTS model; avoided --force reruns | Narration completed (or write what happened) | runs.jsonl, narration stage | | |

## Build-time notes already known
- Subtitle burn-in via FFmpeg `subtitles` (libass) rendered nothing in my sandbox even though events parsed; replaced with Pillow overlay PNGs, which also removes font-path surprises across machines.
