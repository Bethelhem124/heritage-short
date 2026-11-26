"""Stage: assembly, all from storyboard.json. Per shot: crop to 9:16 and 16:9, hold to narration length.
Then concat, end card, English subtitles, narration + score with sidechain ducking, loudnorm to -14 LUFS."""
import subprocess, time, json, wave
from PIL import Image, ImageDraw, ImageFont
from common import *

FPS = 24
RATIOS = {"vertical": (1080, 1920), "horizontal": (1920, 1080)}

def run(cmd, cwd=None):
    subprocess.run(cmd, check=True, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).decode().strip())

def srt_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"

def wrap(text, width=38):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur: lines.append(cur); cur = w
        else: cur = f"{cur} {w}".strip()
    if cur: lines.append(cur)
    return "\n".join(lines[:2] if len(lines) > 2 else lines)

def end_card_png(path, w, h, text):
    im = Image.new("RGB", (w, h), (15, 15, 20)); d = ImageDraw.Draw(im)
    f = find_font(int(min(w, h) * 0.06))
    bb = d.textbbox((0, 0), text, font=f); d.text(((w - bb[2]) / 2, (h - bb[3]) / 2), text, font=f, fill="white"); im.save(path)


def find_font(size):
    import os
    for p in [os.getenv("SUBTITLE_FONT", ""), "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        try:
            if p: return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

def subtitle_png(path, w, h, text, vertical):
    """Burned-in English subtitle drawn with Pillow (no libass dependency). Two lines max, kept in the safe area."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    size = int(h * 0.026) if vertical else int(h * 0.045); f = find_font(size)
    maxw = int(w * 0.84); lines, cur = [], ""
    for word in text.split():
        t = f"{cur} {word}".strip()
        if d.textlength(t, font=f) > maxw and cur: lines.append(cur); cur = word
        else: cur = t
    if cur: lines.append(cur)
    lh = int(size * 1.3); bottom = h - (int(h * 0.20) if vertical else int(h * 0.08)); y = bottom - lh * len(lines)
    for ln in lines:
        x = (w - d.textlength(ln, font=f)) / 2
        d.text((x, y), ln, font=f, fill=(255, 255, 255, 255), stroke_width=max(2, size // 12), stroke_fill=(0, 0, 0, 255)); y += lh
    im.save(path)

def main():
    sb = load_storyboard(); t0 = time.time(); A = OUT / "assemble"; A.mkdir(parents=True, exist_ok=True); cache = Cache("assemble")
    pad = 0.8; end_s = sb.get("end_card", {}).get("seconds", 3); end_text = sb.get("end_card", {}).get("text", "Made with AI")
    tl, t = [], 0.0
    for s in sb["shots"]:
        wav = OUT / "narration" / f"{s['id']}.wav"; n = dur(wav) if wav.exists() else 0
        L = max(s["duration"], n + pad); tl.append({"id": s["id"], "start": t, "len": L, "text": s.get("subtitle_en") or s["narration"]}); t += L
    total = t + end_s; (A / "timeline.json").write_text(json.dumps({"shots": tl, "total": total}, indent=1))
    # subtitles
    srt = "\n".join(f"{i}\n{srt_time(x['start'] + 0.2)} --> {srt_time(x['start'] + x['len'] - 0.2)}\n{wrap(x['text'])}\n" for i, x in enumerate(tl, 1))
    (A / "subs.srt").write_text(srt, encoding="utf-8")
    # voice track: each narration padded to its shot length, silence for the end card
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]; fc = []
    for i, x in enumerate(tl):
        wav = OUT / "narration" / f"{x['id']}.wav"
        if wav.exists(): cmd += ["-i", str(wav)]
        else: cmd += ["-f", "lavfi", "-t", str(x["len"]), "-i", "anullsrc=r=24000:cl=mono"]
        fc.append(f"[{i}:a]aresample=48000,apad=whole_dur={x['len']},atrim=0:{x['len']}[a{i}]")
    fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{end_s}[aend]")
    fc.append("".join(f"[a{i}]" for i in range(len(tl))) + f"[aend]concat=n={len(tl) + 1}:v=0:a=1[voice]")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[voice]", "-ar", "48000", str(A / "voice.wav")])
    # music ducked under voice, then loudnorm
    run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(OUT / "music" / "score.wav"), "-i", str(A / "voice.wav"),
         "-filter_complex",
         f"[0:a]atrim=0:{total},volume=0.55,afade=t=out:st={total - 3}:d=3[m];[1:a]asplit=2[v1][v2];"
         f"[m][v1]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[duck];"
         f"[v2][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1:LRA=11[mix]",
         "-map", "[mix]", "-ar", "48000", str(A / "mix.wav")])
    for name, (W, H) in RATIOS.items():
        print(f"[{name}] cutting shots...", flush=True)
        segs = []
        for s, x in zip(sb["shots"], tl):
            src = OUT / "shots" / f"{s['id']}.mp4"; seg = A / f"{name}_{s['id']}.mp4"; h = sha(file_sha(src), name, x["len"])
            if not force() and cache.hit(f"{name}_{s['id']}", h, seg): segs.append(seg); continue
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                 f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration={x['len']},trim=duration={x['len']},setsar=1",
                 "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(seg)])
            cache.set(f"{name}_{s['id']}", h); segs.append(seg)
        card_png = A / f"{name}_end.png"; end_card_png(card_png, W, H, end_text); card = A / f"{name}_end.mp4"
        run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(card_png), "-t", str(end_s), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(card)])
        (A / f"{name}_list.txt").write_text("".join(f"file '{p.name}'\n" for p in segs + [card]))
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{name}_list.txt", "-c", "copy", f"{name}_video.mp4"], cwd=A)
        print(f"[{name}] adding subtitles and sound (1-3 minutes, please wait)...", flush=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", f"{name}_video.mp4", "-i", "mix.wav"]; chain = []; last = "0:v"
        for i, x in enumerate(tl):
            png = f"{name}_sub_{x['id']}.png"; subtitle_png(A / png, W, H, x["text"], name == "vertical"); cmd += ["-i", png]
            chain.append(f"[{last}][{i + 2}:v]overlay=0:0:enable='between(t,{x['start'] + 0.2:.2f},{x['start'] + x['len'] - 0.2:.2f})'[v{i}]"); last = f"v{i}"
        run(cmd + ["-filter_complex", ";".join(chain), "-map", f"[{last}]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "192k", "-shortest", f"../film_{name}.mp4"], cwd=A)
        print("wrote", OUT / f"film_{name}.mp4", f"({dur(OUT / f'film_{name}.mp4'):.1f}s)")
    log_call("assemble", "ffmpeg", {"ratios": list(RATIOS), "total_s": total}, latency_s=time.time() - t0)

if __name__ == "__main__":
    main()