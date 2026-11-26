"""Switch the narration in storyboard.json to Amharic. English subtitles stay as they are.
Run from the project folder:  py use_amharic.py   then:  py run_all.py narration --force"""
import json
from pathlib import Path

AM = {
 "s01": "በአዳማ በምትገኘው ትንሿ የቦኩ ሸነን ቀበሌ ዘሪሁን የሚባል ልጅ ተወለደ።",
 "s02": "ዘሪሁን ጥሩ ልጅ ነበር። ለቤተሰቦቹ ይታዘዛል፤ የቻለውንም ሁሉ ያግዛቸው ነበር።",
 "s03": "እናቱ ጠላ ትሸጥ ነበር። ደንበኞች ጠላ ሊጠጡ ወደ ቤታቸው ሲመጡ ዘሪሁን ያስተናግዳቸው ነበር።",
 "s04": "እያስተናገደም እንኳ መጽሐፍ ከጎኑ አይርቅም ነበር። ከሁሉም ይበልጥ የሚወደው ሂሳብን ነበር።",
 "s05": "ቤተሰቦቹ የትራንስፖርት ገንዘብ ይሰጡት ነበር። እርሱ ግን በእግሩ ይሄድና ገንዘቡን መጽሐፍ ለመግዛት ያጠራቅም ነበር።",
 "s06": "በትምህርት ቤቱ ሁልጊዜ አንደኛ ይወጣ ነበር።",
 "s07": "በዩኒቨርሲቲ መግቢያ ፈተና ጥሩ ውጤት አምጥቶ አዲስ አበባ ሳይንስና ቴክኖሎጂ ዩኒቨርሲቲ ገባ።",
 "s08": "ኤሌክትሮ ሜካኒካል ምህንድስና ተምሮ በከፍተኛ ማዕረግ ተመረቀ። ለመጽሐፍ ብሎ በእግሩ የሄደው ልጅ መሃንዲስ ሆነ።",
}
p = Path(__file__).parent / "storyboard.json"
sb = json.loads(p.read_text(encoding="utf-8"))
sb["meta"]["language"] = "am"
n = 0
for s in sb["shots"]:
    if s["id"] in AM:
        s["narration"] = AM[s["id"]]; n += 1
p.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Updated {n} shots to Amharic narration. Subtitles are still English.")
