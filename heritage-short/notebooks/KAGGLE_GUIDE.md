# Kaggle / Colab guide (GPU work happens here, the rest runs locally)

Naming contract so GPU outputs plug into the pipeline without code changes:
- video: copy to `outputs/shots/sXX_wan.mp4` (then `make shots assemble`)
- music: copy to `outputs/music/score.wav` (then `make assemble`)

## Wan 2.2 TI2V-5B (image-to-video)
1. New Kaggle notebook, Accelerator = GPU T4 x2, Internet on (phone-verified account).
2. Upload your keyframes (`outputs/keyframes/*.png`) as a Kaggle dataset.
3. Follow the current model card for the exact diffusers/ComfyUI loading code: https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B (I could not verify the API from here, so treat any snippet as a starting point).
4. Draft at 480p first; use fp16 on T4 (bf16 is slow or unsupported there); save each clip the moment it finishes; time each clip and write the seconds into COSTS.md.
5. Prompt = motion + camera only, for example "she slowly turns her head, camera static, soft wind". One gentle movement per clip.
6. Trim weak first/last half seconds in the edit, not by regenerating.

## ACE-Step 1.5 (score)
1. Follow https://github.com/ACE-Step/ACE-Step-1.5 for install and the generation call.
2. Caption from `storyboard.json` `music.caption`; set tempo and key in the metadata fields, not the caption; mark instrumental; 30 to 60 s.
3. Generate 3 candidates, listen under the narration, choose one, write why in EXPERIMENTS.md. Save as `score.wav`.

## If GPUs fail you
The pipeline already falls back to Ken Burns pan/zoom over your keyframes and a synthetic pad. Write the failure in FAILURES.md and ship; a narrated, scored, subtitled sequence of stills is a valid film.
