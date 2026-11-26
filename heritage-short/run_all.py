"""Cross-platform alternative to `make film`.
  python run_all.py                 run every stage
  python run_all.py narration       run one stage (validate|narration|keyframes|shots|music|assemble|costs|smoke)
  python run_all.py keyframes --only s03 --force
"""
import subprocess, sys
from pathlib import Path
FILES = {"smoke": "smoke_test"}
STAGES = ["validate", "narration", "keyframes", "shots", "music", "assemble"]
args = sys.argv[1:]
which = [args[0]] if args and not args[0].startswith("--") else STAGES
extra = args[1:] if args and not args[0].startswith("--") else args
for st in which:
    print(f"\n=== {st} ===")
    subprocess.run([sys.executable, f"{FILES.get(st, st)}.py", *(extra if st not in ("validate",) else [])], cwd=Path(__file__).parent / "pipeline", check=True)
print("\nDone. Films are in outputs/film_vertical.mp4 and outputs/film_horizontal.mp4" if which == STAGES else "")