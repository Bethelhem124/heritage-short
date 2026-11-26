"""Shared helpers: storyboard loading and validation, content hashing for caching,
retries, and the runs.jsonl call log. Secrets come from environment variables only."""
import hashlib, json, os, time, functools
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RUNS = ROOT / "runs.jsonl"


def load_env():
    """Load .env (never committed) into os.environ without extra dependencies."""
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()


def load_storyboard(path=None):
    from jsonschema import validate
    sb = json.loads(Path(path or ROOT / "storyboard.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schema" / "storyboard.schema.json").read_text())
    validate(sb, schema)
    ids = [s["id"] for s in sb["shots"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate shot ids")
    return sb


def sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True, ensure_ascii=False).encode() if not isinstance(p, bytes) else p)
    return h.hexdigest()[:16]


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16] if Path(path).exists() else "none"


def redact(text):
    """Remove API keys from any text before it is printed or written to runs.jsonl."""
    import re
    text = str(text)
    for k in ("GEMINI_API_KEY", "CF_API_TOKEN"):
        v = os.getenv(k)
        if v: text = text.replace(v, "***")
    return re.sub(r"(key=)[^&\s']+", r"\1***", text)


def gemini_get_models(key):
    import requests
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key}, timeout=60)
    r.raise_for_status()
    return [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]


def log_call(stage, model, params, seed=None, latency_s=0.0, cost_usd=0.0, ok=True, cached=False, note=""):
    """One line per model call. cost_usd is the list-price equivalent, 0 on free tiers."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "stage": stage, "model": model, "params": params,
           "seed": seed, "latency_s": round(latency_s, 3), "cost_usd_list": cost_usd, "ok": ok,
           "cached": cached, "note": redact(note)}
    with open(RUNS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def retry(times=3, delay=2.0):
    """Retry with exponential backoff; failures are logged to runs.jsonl by the caller."""
    def deco(fn):
        @functools.wraps(fn)
        def wrap(*a, **k):
            last = None
            for i in range(times):
                try:
                    return fn(*a, **k)
                except Exception as e:  # noqa
                    last = e
                    time.sleep(delay * (2 ** i))
            raise last
        return wrap
    return deco


class Cache:
    """Stage cache: an output is reused when the hash of its inputs is unchanged."""
    def __init__(self, stage):
        self.path = OUT / stage / "_cache.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}

    def hit(self, key, h, out_path):
        return self.data.get(key) == h and Path(out_path).exists()

    def set(self, key, h):
        self.data[key] = h
        self.path.write_text(json.dumps(self.data, indent=1))


def only_arg():
    """--only s03 regenerates a single shot."""
    import sys
    return sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None


def force():
    import sys
    return "--force" in sys.argv
