# Architecture

## Contract
`storyboard.json` is validated against `schema/storyboard.schema.json` (JSON Schema, draft-07) at the start of every stage (`common.load_storyboard`). A bad storyboard fails before any model call is made. Shots need ids `s01..s12`, 8 to 12 shots, a stated `reason`, prompts, narration.

## Stages
Each stage is a standalone script that reads the storyboard and writes into `outputs/<stage>/`. Stages communicate only through files, so any stage can be rerun alone (`make narration`, `make keyframes`, ...).

## Caching
Each output is stored with a hash of its inputs in `outputs/<stage>/_cache.json`. Inputs hashed: narration = text + style + model + voice; keyframes = full prompt + seed + model; shots = keyframe hash + clip hash + motion prompt; assembly segments = clip hash + ratio + length. If the hash and the file both exist, the stage logs `cached: true` and skips the call. `--only sXX` and `--force` override.

## Failure handling
- `common.retry`: 3 attempts, exponential backoff, on every network call.
- No key or provider failure: stages that have a fallback write a clearly labelled placeholder and log `note: PLACEHOLDER` so the film can still be assembled and the gap is visible in `runs.jsonl`.
- Quota or GPU limits (Kaggle): shot and music stages pick up files you copy into `outputs/` by naming convention, so GPU work done elsewhere plugs in without code changes.
- Secrets only from environment variables or `.env` (git-ignored).

## Assembly
Per shot length = max(planned duration, narration length + 0.8 s). Each shot is scaled to cover then centre-cropped to 1080x1920 and 1920x1080. A 3 s end card ("Made with AI") closes the film. English subtitles are drawn with Pillow into transparent PNGs and overlaid with timing (kept inside the safe area; no dependency on libass fonts). Narration is padded per shot and concatenated; the score is looped, faded, ducked under the voice with `sidechaincompress` (threshold 0.02, ratio 6, attack 300 ms, release 1500 ms), mixed and normalised with `loudnorm` to -14 LUFS, true peak -1 dB. Measured on the template build: -14.2 LUFS.

## Known limits (be honest in the interview)
- FLUX schnell on Cloudflare takes no reference image, so consistency relies on one style block, fixed character descriptions and fixed seeds (see EXPERIMENTS.md).
- Keyframes are 1024x1024 and cropped to both ratios, so the 16:9 version is soft; subjects are kept central in the prompts.
