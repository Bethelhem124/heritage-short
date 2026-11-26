"""Stage: keyframes. Style block + character descriptions + shot prompt -> one 1024x1024 image per shot
(subject kept central so both 9:16 and 16:9 crops work). Cloudflare Workers AI FLUX when keys exist,
otherwise a labelled placeholder image so the pipeline still runs."""
import os, time, base64, io, requests
from PIL import Image, ImageDraw, ImageFont
from common import *

def full_prompt(sb, s):
    chars = "; ".join(c["description"] for c in sb["characters"] if c["id"] in s.get("characters", []))
    return ", ".join(p for p in [chars, s["image_prompt"], sb["style"]["block"], "subject centered in frame"] if p)

@retry(3, 4)
def cf_image(prompt, seed, model, acc, tok):
    """Same simple request the smoke test uses. 'seed' is only sent if CF_USE_SEED=1 (it caused HTTP 400 on some accounts)."""
    body = {"prompt": prompt[:1900], "steps": 4}
    if os.getenv("CF_USE_SEED") == "1":
        body["seed"] = seed
    r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}",
        headers={"Authorization": f"Bearer {tok}"}, json=body, timeout=180)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {redact(r.text)[:300]}")
    if r.headers.get("content-type", "").startswith("image"):
        return r.content
    return base64.b64decode(r.json()["result"]["image"])

def placeholder(path, sid, prompt):
    im = Image.new("RGB", (1024, 1024), (60 + hash(sid) % 80, 70, 90)); d = ImageDraw.Draw(im)
    d.text((40, 40), f"{sid} PLACEHOLDER", fill="white")
    y = 100
    for i in range(0, min(len(prompt), 400), 55):
        d.text((40, y), prompt[i:i + 55], fill=(230, 230, 230)); y += 22
    im.save(path)

def main():
    sb = load_storyboard(); d = OUT / "keyframes"; d.mkdir(parents=True, exist_ok=True); cache = Cache("keyframes")
    acc, tok = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_API_TOKEN")
    model = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
    for s in sb["shots"]:
        if only_arg() and only_arg() != s["id"]: continue
        out = d / f"{s['id']}.png"; prompt = full_prompt(sb, s); seed = s.get("seed", sb["style"].get("seed", 42))
        h = sha(prompt, seed, model, bool(acc and tok))
        if not force() and cache.hit(s["id"], h, out):
            log_call("keyframes", model, {"shot": s["id"]}, seed=seed, cached=True); print(s["id"], "cached"); continue
        t = time.time()
        if acc and tok:
            Image.open(io.BytesIO(cf_image(prompt, seed, model, acc, tok))).convert("RGB").resize((1024, 1024)).save(out); note = ""
        else:
            placeholder(out, s["id"], prompt); note = "PLACEHOLDER image (no Cloudflare keys)"
        cache.set(s["id"], h)
        log_call("keyframes", model if acc and tok else "placeholder", {"shot": s["id"], "prompt": prompt, "steps": 4, "seed_sent": os.getenv("CF_USE_SEED") == "1"},
                 seed=seed, latency_s=time.time() - t, note=note)
        print(s["id"], "keyframe", note)

if __name__ == "__main__":
    main()
