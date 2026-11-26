import os
from pathlib import Path
from dotenv import load_dotenv
from addisai import AddisAI

load_dotenv()

api_key = os.getenv("ADDIS_API_KEY")
if not api_key:
    raise ValueError("ADDIS_API_KEY not found in .env")

addis = AddisAI(api_key=api_key)

text = "በአዳማ በምትገኘው ትንሿ የቦኩ ሸነን ቀበሌ ዘሪሁን የሚባል ልጅ ተወለደ።"

clip = addis.voice.generate(
    voice_id=os.getenv("ADDIS_VOICE", "am-yohanes-calm"),
    language="am",
    text=text,
    output_format="wav_44100",
)

out = Path("outputs/narration")
out.mkdir(parents=True, exist_ok=True)
path = out / "addis_test.wav"
clip.to_file(str(path))

print("SUCCESS!")
print("Saved to:", path)
print("Usage:", clip.usage)