from common import load_storyboard
sb = load_storyboard()
words = sum(len(s["narration"].split()) for s in sb["shots"])
total = sum(s["duration"] for s in sb["shots"])
print(f"storyboard OK: {len(sb['shots'])} shots, {total:.0f}s planned, {words} narration words")
if any("REPLACE" in str(v) for v in [sb]):
    print("WARNING: storyboard still contains REPLACE placeholders")
