"""Stage: narration. One WAV per shot.
Prefers AddisAI (Amharic) when ADDIS_API_KEY is set.
Falls back to Gemini TTS or silence so the rest of the pipeline can still run.
"""
import os
import time
import base64
import wave
import requests
from pathlib import Path
from common import *

RATE = 24000  # only used for Gemini / silence path


def postprocess(pcm, trim_end=None, fade=0.12):
    """Remove the click at the end of TTS audio (Gemini path)."""
    import numpy as np
    trim_end = float(os.getenv("TTS_TRIM_END", "0.15")) if trim_end is None else trim_end
    pcm = pcm[: len(pcm) // 2 * 2]
    x = np.frombuffer(pcm, dtype="<i2").astype(np.float32)
    cut = int(RATE * trim_end)
    if len(x) > cut + RATE:
        x = x[:-cut]
    f = min(int(RATE * fade), len(x))
    x[-f:] *= np.linspace(1.0, 0.0, f)
    return x.astype("<i2").tobytes()


def write_wav(path, pcm, rate=RATE):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def _call_gemini(text, style, model, voice, key):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json={
            "contents": [{"parts": [{"text": f"{style}: {text}" if style else text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}
                },
            },
        },
        timeout=120,
    )
    if not r.ok:
        body = redact(r.text)
        if r.status_code == 429:
            import re
            m = re.search(r'retry in ([0-9.]+)s|"retryDelay":\s*"([0-9.]+)s"', body)
            wait = float(m.group(1) or m.group(2)) if m else 30.0
            kind = "DAILY" if "PerDay" in body or "per day" in body.lower() else "RATE"
            raise RuntimeError(f"HTTP 429 {kind} wait={wait}")
        raise RuntimeError(f"HTTP {r.status_code}: {body[:200]}")
    return base64.b64decode(
        r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    )


_state = {"model": None, "dead": set()}


def tts_gemini(text, style, model, voice, key):
    model = _state["model"] or model
    last = None
    for attempt in range(8):
        try:
            return _call_gemini(text, style, model, voice, key)
        except RuntimeError as e:
            last = e
            msg = str(e)
            if "429 RATE" in msg:
                wait = min(float(msg.split("wait=")[1]) + 3, 75)
                print(f"  rate limit, waiting {wait:.0f}s ...", flush=True)
                time.sleep(wait)
                continue
            if "429 DAILY" in msg or "HTTP 404" in msg or "HTTP 400" in msg:
                _state["dead"].add(model)
                cands = [
                    m
                    for m in gemini_get_models(key)
                    if "tts" in m and m not in _state["dead"]
                ]
                if not cands:
                    raise
                model = cands[0]
                _state["model"] = model
                print(
                    f"  switching to TTS model {model} (set GEMINI_TTS_MODEL={model} in .env to keep it)",
                    flush=True,
                )
                continue
            time.sleep(3 * (attempt + 1))
    raise last


def tts_addis(text, voice_id):
    """Generate with Addis Voices 2 and return (wav_bytes, sample_rate, usage)."""
    from addisai import AddisAI

    addis = AddisAI()  # reads ADDIS_API_KEY from environment
    clip = addis.voice.generate(
        voice_id=voice_id,
        language="am",
        text=text,
        output_format="wav_44100",
    )
    return clip.content(), 44100, clip.usage


def main():
    sb = load_storyboard()
    d = OUT / "narration"
    d.mkdir(parents=True, exist_ok=True)
    cache = Cache("narration")

    addis_key = os.getenv("ADDIS_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    voice_addis = os.getenv("ADDIS_VOICE", "am-yohanes-calm")
    model = os.getenv("GEMINI_TTS_MODEL", "gemini-2.0-flash-exp")
    voice_gemini = os.getenv("GEMINI_VOICE", "Kore")
    style = os.getenv("VOICE_STYLE", sb["meta"].get("voice_style", ""))

    use_addis = bool(addis_key)
    if use_addis:
        print(f"Using AddisAI voice = {voice_addis}")
    elif gemini_key:
        print("Using Gemini TTS (Addis key not set)")
    else:
        print("No TTS key → writing silence placeholders")

    for s in sb["shots"]:
        if only_arg() and only_arg() != s["id"]:
            continue

        out = d / f"{s['id']}.wav"
        h = sha(
            s["narration"],
            voice_addis if use_addis else (style, model, voice_gemini),
            "addis-v1" if use_addis else "postprocess-v2",
            bool(addis_key or gemini_key),
        )

        if not force() and cache.hit(s["id"], h, out):
            log_call(
                "narration",
                "addis" if use_addis else (model or "placeholder"),
                {"shot": s["id"]},
                cached=True,
            )
            print(s["id"], "cached")
            continue

        t = time.time()
        note = ""
        try:
            if use_addis:
                wav_bytes, rate, usage = tts_addis(s["narration"], voice_addis)
                out.write_bytes(wav_bytes)
                note = f"Addis usage={usage}"
                model_used = f"addis:{voice_addis}"
            elif gemini_key:
                pcm = postprocess(
                    tts_gemini(s["narration"], style, model, voice_gemini, gemini_key)
                )
                write_wav(out, pcm)
                model_used = _state["model"] or model
                time.sleep(float(os.getenv("TTS_PACE", "6")))
            else:
                # silence placeholder so later stages still run
                pcm = b"\x00\x00" * int(
                    RATE * max(2.0, len(s["narration"].split()) / 2.3)
                )
                write_wav(out, pcm)
                note = "PLACEHOLDER silence (no key)"
                model_used = "placeholder"
        except Exception as e:
            print(f"  ERROR {s['id']}: {e}")
            raise

        cache.set(s["id"], h)
        log_call(
            "narration",
            model_used,
            {
                "shot": s["id"],
                "voice": voice_addis if use_addis else voice_gemini,
                "chars": len(s["narration"]),
            },
            latency_s=time.time() - t,
            note=note,
        )
        print(s["id"], "narration", note or "ok")


if __name__ == "__main__":
    main()