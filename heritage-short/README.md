# Heritage Short: a storyboard-driven film pipeline

One file, `storyboard.json`, is the contract between every stage. Change one shot, rerun, and only that shot regenerates.

## Run it (one command)
```bash
git clone <this repo> && cd heritage-short
pip install -r requirements.txt        # needs ffmpeg + ffprobe on PATH
cp .env.example .env                   # add your keys (never commit .env)
make film                              # or on Windows: python run_all.py
```
Outputs: `outputs/film_vertical.mp4` (9:16) and `outputs/film_horizontal.mp4` (16:9). With no keys, every stage falls back to a clearly labelled placeholder so the whole pipeline still runs end to end.

## Stages
| Stage | Script | Reads | Writes | Provider (free) | Fallback |
|---|---|---|---|---|---|
| validate | `pipeline/validate.py` | storyboard.json + schema | none | none | none |
| narration | `narration.py` | `narration` per shot | `outputs/narration/sXX.wav` | Gemini TTS | silence (logged as placeholder) |
| keyframes | `keyframes.py` | style block, characters, `image_prompt` | `outputs/keyframes/sXX.png` | Cloudflare Workers AI FLUX | placeholder image |
| shots | `shots.py` | keyframe, `motion_prompt` | `outputs/shots/sXX.mp4` | Wan 2.2 on Kaggle (copy `sXX_wan.mp4` in) | FFmpeg Ken Burns |
| music | `music.py` | `music` block | `outputs/music/score.wav` | ACE-Step on Kaggle (copy `score.wav` in) | synthetic pad |
| assemble | `assemble.py` | all of the above | `outputs/film_*.mp4` | FFmpeg | none |

## Regenerate one shot
```bash
# edit shots[2].image_prompt (or .narration) in storyboard.json, then:
make film                              # or on Windows: python run_all.py
make keyframes ARGS="--only s03 --force"   # force a single shot
```

## Logging and cost
Every model call appends one line to `runs.jsonl` (model, params, seed, latency, list-price cost, cached, note). `make costs` prints a per-stage table for COSTS.md.

## Documents
DESIGN.md (audience, user tests) | ARCHITECTURE.md | EXPERIMENTS.md | FAILURES.md | COSTS.md | ETHICS.md | `notebooks/KAGGLE_GUIDE.md`

Everything in the film is AI-generated and labelled as such (end card plus the platform AI label).
