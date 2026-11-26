"""Stage: moving shots. Uses a Wan 2.2 clip if you copied one to outputs/shots/<id>_wan.mp4
(made on Kaggle, see notebooks/). Otherwise falls back to a Ken Burns pan/zoom over the keyframe."""
import subprocess, time
from common import *
FPS = 24

def kb_filter(motion, frames):
    m = motion.lower()
    z = f"min(1.0+0.30*on/{frames},1.3)"
    if "pull" in m or "zoom out" in m: z = f"max(1.3-0.30*on/{frames},1.0)"
    x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if "pan right" in m: z = "1.2"; x = f"(iw-iw/zoom)*on/{frames}"
    elif "pan left" in m: z = "1.2"; x = f"(iw-iw/zoom)*(1-on/{frames})"
    elif "tilt up" in m: z = "1.2"; y = f"(ih-ih/zoom)*(1-on/{frames})"
    elif "tilt down" in m: z = "1.2"; y = f"(ih-ih/zoom)*on/{frames}"
    return f"scale=2160:2160,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1080x1080:fps={FPS}"

def main():
    sb = load_storyboard(); d = OUT / "shots"; d.mkdir(parents=True, exist_ok=True); cache = Cache("shots")
    for s in sb["shots"]:
        if only_arg() and only_arg() != s["id"]: continue
        wan = d / f"{s['id']}_wan.mp4"; out = d / f"{s['id']}.mp4"; kf = OUT / "keyframes" / f"{s['id']}.png"
        secs = s["duration"] + 3  # headroom: assembly trims to narration length
        h = sha(file_sha(kf), file_sha(wan), s["motion_prompt"], secs)
        if not force() and cache.hit(s["id"], h, out):
            log_call("shots", "cache", {"shot": s["id"]}, cached=True); print(s["id"], "cached"); continue
        t = time.time()
        if wan.exists():
            out.write_bytes(wan.read_bytes()); model, note = "wan2.2-ti2v-5b (Kaggle)", "clip copied from Kaggle"
        else:
            frames = int(secs * FPS)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(kf), "-vf", kb_filter(s["motion_prompt"], frames),
                            "-frames:v", str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
            model, note = "ffmpeg-kenburns", "fallback pan/zoom"
        cache.set(s["id"], h)
        log_call("shots", model, {"shot": s["id"], "motion": s["motion_prompt"]}, latency_s=time.time() - t, note=note)
        print(s["id"], note)

if __name__ == "__main__":
    main()
