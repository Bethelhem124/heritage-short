"""Stage: music. Uses outputs/music/score.wav if you generated one with ACE-Step (see notebooks/).
Otherwise writes a soft synthetic pad as a placeholder so assembly and ducking can be tested."""
import time, wave, numpy as np
from common import *

def main():
    sb = load_storyboard(); d = OUT / "music"; d.mkdir(parents=True, exist_ok=True); out = d / "score.wav"
    if out.exists() and not force():
        log_call("music", "score.wav", {"caption": sb["music"]["caption"]}, cached=True); print("score present"); return
    t = time.time(); sr = 44100; n = sr * 60; x = np.arange(n) / sr
    chords = [(146.8, 174.6, 220.0), (130.8, 164.8, 196.0), (116.5, 146.8, 174.6), (110.0, 138.6, 164.8)]
    sig = np.zeros(n)
    for i in range(0, 60, 6):
        f = chords[(i // 6) % 4]; seg = slice(i * sr, min((i + 6) * sr, n)); tt = x[seg]
        env = np.minimum(1, np.minimum((tt - tt[0]) / 1.5, (tt[-1] - tt) / 1.5))
        sig[seg] = sum(np.sin(2 * np.pi * fr * tt) for fr in f) / 3 * env
    pcm = (sig * 0.3 * 32767).astype("<i2")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    log_call("music", "placeholder-synth", {"caption": sb["music"]["caption"]}, latency_s=time.time() - t, note="PLACEHOLDER pad; replace with ACE-Step score.wav")
    print("placeholder score written")

if __name__ == "__main__":
    main()
