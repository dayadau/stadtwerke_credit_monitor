"""Run extraction prompt v2 on selected utilities via OpenRouter.

AI reads and copies; this script only fills the prompt, calls the model and saves
the raw answer. No numbers are changed here (scoring: code/4_tests/score_extraction.py).

Usage (from the repo root, on your own machine):
    export OPENROUTER_API_KEY=sk-or-...        # or put it in .env (gitignored)
    python3 code/2_extraction/extract_llm.py --model <openrouter-model-id> --gold
    python3 code/2_extraction/extract_llm.py --model <id> --ids r02 r05
    python3 code/2_extraction/extract_llm.py --model <id> --all       # every data/pages/rXX_pages.txt
    python3 code/2_extraction/extract_llm.py --model <id> --gold --prompt prompts/extract_v2_0.txt
                                                         # other prompt -> own output folder (D6)

Answer length: no limit is sent since 7 Dec 2026 (Speyer r14 was cut off at 16,000 tokens).
The model's own maximum applies. --max-tokens N sets a limit again.

Model ids: copy them from https://openrouter.ai/models (e.g. one cheap, one strong).

python3 code/2_extraction/extract_llm.py --model nvidia/nemotron-3-ultra-550b-a55b:free --gold
python3 code/2_extraction/extract_llm.py --model anthropic/claude-haiku-5.5 --gold
python3 code/2_extraction/extract_llm.py --model anthropic/claude-sonnet-5.5 --gold

Output:
    data/extracted/raw/<model_slug>/<id>.json        parsed JSON (or {"_parse_error": ...})
    data/extracted/raw/<model_slug>/<id>.raw.txt     the model's answer, unchanged
    data/extracted/raw/<model_slug>/run_log.csv      tokens, cost, seconds, status per call
"""
import argparse, csv, json, os, re, sys, time, hashlib
from datetime import datetime, timezone
from pathlib import Path

import urllib.request, urllib.error   # standard library only (no 'requests' needed)
import ssl


def ssl_context():
    """Certificates for HTTPS. Python from python.org on a Mac ships without them
    (error CERTIFICATE_VERIFY_FAILED), so fall back to certifi or the Mac's own file."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    for f in ("/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem"):
        if os.path.exists(f):
            return ssl.create_default_context(cafile=f)
    return ssl.create_default_context()

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[1].iterdir() if p.is_dir()]  # find scripts in the other code folders
from fields import GOLD_SET  # noqa: E402

PROMPT_FILE = ROOT / "prompts" / "extract_v2.txt"
PAGES_DIR = ROOT / "data" / "pages"
OUT_ROOT = ROOT / "data" / "extracted" / "raw"
URL = "https://openrouter.ai/api/v1/chat/completions"
SSL_CTX = None   # set in main()


def load_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("OPENROUTER_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("No OPENROUTER_API_KEY in environment or .env")
    return key


def build_prompt(uid, prompt_file=PROMPT_FILE):
    meta = json.loads((PAGES_DIR / f"{uid}.json").read_text(encoding="utf-8"))
    pages = (PAGES_DIR / f"{uid}_pages.txt").read_text(encoding="utf-8")
    template = prompt_file.read_text(encoding="utf-8")
    # drop the header comment lines (start with '#') - they are notes for humans
    template = "\n".join(l for l in template.splitlines() if not l.startswith("#")).lstrip()
    prompt = (template.replace("{UTILITY_ID}", uid)
                      .replace("{REPORT_FILE}", meta["report_file"])
                      .replace("{PAGES}", pages))
    return prompt, meta["report_file"]


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)          # tolerate fences, but log it
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found")
    return json.loads(t[start:end + 1])


def call(model, prompt, key, max_tokens):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "usage": {"include": True},
    }
    if max_tokens:
        body["max_tokens"] = max_tokens
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
               "X-Title": "Stadtwerke Credit Monitor (FIN 6080)"}
    for attempt in range(3):
        req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                     headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=300, context=SSL_CTX) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            code, text = e.code, e.read().decode("utf-8", "replace")
        except (urllib.error.URLError, TimeoutError) as e:
            code, text = 0, f"network error / timeout: {e}"
        if code in (0, 429, 500, 502, 503) and attempt < 2:
            print(f"   retry in {10 * (attempt + 1)} s ({code}: {text[:120]})", flush=True)
            time.sleep(10 * (attempt + 1)); continue
        if code == 400 and "response_format" in text and "response_format" in body:
            body.pop("response_format"); continue   # some models do not support JSON mode
        raise RuntimeError(f"HTTP {code}: {text[:500]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--gold", action="store_true")
    g.add_argument("--all", action="store_true")
    g.add_argument("--ids", nargs="+")
    ap.add_argument("--max-tokens", type=int, default=None, help="limit the answer length (default: no limit)")
    ap.add_argument("--prompt", help="other prompt file; outputs go to <model_slug>__<prompt name>/")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()

    ids = (list(GOLD_SET) if a.gold else a.ids if a.ids else
           sorted(p.name.split("_")[0] for p in PAGES_DIR.glob("r*_pages.txt")))
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", a.model)
    prompt_file = (ROOT / a.prompt) if a.prompt else PROMPT_FILE
    if prompt_file != PROMPT_FILE:
        slug += "__" + prompt_file.stem
    out = OUT_ROOT / slug
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "run_log.csv"
    new_log = not log_path.exists() or log_path.stat().st_size == 0
    key = load_key()
    global SSL_CTX
    SSL_CTX = ssl_context()
    prompt_hash = hashlib.sha256(prompt_file.read_bytes()).hexdigest()[:12]

    with open(log_path, "a", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        if new_log:
            w.writerow(["timestamp_utc", "model", "utility_id", "prompt_sha12", "status",
                        "prompt_tokens", "completion_tokens", "cost_usd", "seconds", "note"])
            lf.flush()
        for uid in ids:
            target = out / f"{uid}.json"
            if target.exists() and not a.overwrite:
                print(f"{uid}: exists, skipped (use --overwrite)"); continue
            prompt, _ = build_prompt(uid, prompt_file)
            print(f"{uid}: sending to {a.model} ({len(prompt):,} characters) - can take several minutes ...",
                  flush=True)
            t0 = time.time(); note = ""; status = "ok"
            try:
                resp = call(a.model, prompt, key, a.max_tokens)
                text = resp["choices"][0]["message"]["content"] or ""
                (out / f"{uid}.raw.txt").write_text(text, encoding="utf-8")
                try:
                    data = parse_json(text)
                    if text.strip().startswith("```"):
                        note = "answer wrapped in markdown fences (rule 10 broken)"
                except Exception as e:
                    data = {"_parse_error": str(e)}; status = "parse_error"
                target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                u = resp.get("usage", {}) or {}
                if resp["choices"][0].get("finish_reason") == "length":
                    status = "truncated"; note = "answer cut off (length limit): rerun before using this file"
                w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), a.model, uid,
                            prompt_hash, status, u.get("prompt_tokens"), u.get("completion_tokens"),
                            u.get("cost"), round(time.time() - t0, 1), note])
            except Exception as e:
                w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), a.model, uid,
                            prompt_hash, "error", "", "", "", round(time.time() - t0, 1), str(e)[:300]])
                print(f"{uid}: ERROR {e}", flush=True)
                lf.flush()
                continue
            lf.flush()
            print(f"{uid}: {status} ({round(time.time()-t0)} s, cost {u.get('cost')})")


if __name__ == "__main__":
    main()
