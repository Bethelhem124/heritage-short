"""Call each provider once and log latency to runs.jsonl. Run first: `python run_all.py smoke`.
Keys are sent in headers and never printed or logged."""
import os, time, requests
from common import log_call, redact, gemini_get_models

def timed(name, fn):
    t = time.time()
    try:
        fn(); ok = True; note = ""
    except Exception as e:
        ok = False; note = redact(e)[:300]
    dt = time.time() - t
    log_call("smoke", name, {}, latency_s=dt, ok=ok, note=note)
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {dt:.1f}s {note}")

def post(url, key, body):
    r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=120)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {redact(r.text)[:200]}")

key = os.getenv("GEMINI_API_KEY")
if key:
    names = []
    try:
        names = gemini_get_models(key)
        print("Your key can see", len(names), "models.")
        print("TTS models:", [n for n in names if "tts" in n])
        print("Text models:", [n for n in names if "flash" in n and "tts" not in n and "image" not in n][:8])
    except Exception as e:
        print("FAIL listing models:", redact(e)[:200])
    tts = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
    timed(f"gemini-tts:{tts}", lambda: post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{tts}:generateContent", key,
        {"contents": [{"parts": [{"text": "Hello."}]}], "generationConfig": {"responseModalities": ["AUDIO"],
         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": os.getenv("GEMINI_VOICE", "Kore")}}}}}))
else:
    print("SKIP gemini (no GEMINI_API_KEY)")

acc, tok = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_API_TOKEN")
if acc and tok:
    cm = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
    def cf():
        r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{cm}",
                          headers={"Authorization": f"Bearer {tok}"}, json={"prompt": "a red apple, studio light", "steps": 4}, timeout=120)
        if not r.ok: raise RuntimeError(f"HTTP {r.status_code}: {redact(r.text)[:200]}")
    timed(f"cloudflare:{cm}", cf)
else:
    print("SKIP cloudflare (no CF_ACCOUNT_ID / CF_API_TOKEN)")
