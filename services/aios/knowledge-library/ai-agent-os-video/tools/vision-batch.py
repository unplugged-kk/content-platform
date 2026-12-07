#!/usr/bin/env python3
"""Primary visual inspection pass over the frame keyframes, using a vision model headlessly.

Why headless: the control-plane session model has no image input, so each batch is
inspected by `pi -p --provider deepseek --model deepseek/deepseek-flash` and the
verbatim UI text is also cross-checked against the Apple Vision OCR index.

Output per batch: inspection/vision/batch-NN.json  {"frames":[...], "raw_len":N}
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCHEMA = """For EACH frame output one JSON object with exactly these keys:
{"frame":"<filename>","timestamp":"<time>","screen_type":"app-ui|browser|talking-head|slide|terminal|other","app_guess":"<visible product name or empty string>","ui_strings":["verbatim readable UI text, max 15 items, one string per visual line"],"prompts_visible":"<verbatim prompt text on screen, else empty>","description":"<2 sentences, factual, no speculation>","confidence":"high|medium|low"}
Only transcribe text you can actually read. Never invent or complete words. If the frame is only a person talking, use screen_type talking-head and an empty ui_strings list. Output a JSON array and nothing else."""


def strip_fence(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    start = text.find("[")
    end = text.rfind("]")
    if start >= 0 and end > start:
        return text[start:end + 1]
    return text


def run_batch(lib: Path, batch: list[dict], out_dir: Path, model: str, provider: str, retries: int = 1) -> dict:
    tag = f"batch-{batch[0]['n']:03d}" if batch else "batch-000"
    tag = f"batch-{batch[0]['n']:03d}"
    listing = "\n".join(f"- {b['path']} (timestamp {b['timestamp']})" for b in batch)
    prompt = f"""{SCHEMA}

The frames, in chronological order, with their timestamps:
{listing}

Return one object per frame in that order."""
    args = [shutil.which("pi") or "pi", "-p", "--provider", provider, "--model", model, "--no-session", prompt]
    args += [f"@{lib / b['path']}" for b in batch]
    last = ""
    for _ in range(retries + 1):
        proc = subprocess.run(args, capture_output=True, text=True)
        last = proc.stdout or proc.stderr
        try:
            parsed = json.loads(strip_fence(last))
            if isinstance(parsed, list) and parsed:
                return {"batch": tag, "frames": parsed, "model": f"{provider}/{model}", "raw_len": len(last)}
        except Exception:
            pass
    return {"batch": tag, "error": "unparsable", "raw": last[:4000], "model": f"{provider}/{model}"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("library", nargs="?", default=".")
    ap.add_argument("--batch-size", type=int, default=6)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="Only the first N batches (smoke runs)")
    ap.add_argument("--provider", default="deepseek")
    ap.add_argument("--model", default="deepseek/deepseek-flash")
    args = ap.parse_args()

    lib = Path(args.library).resolve()
    keyframes = json.loads((lib / "ocr-keyframes.json").read_text(encoding="utf-8"))["keyframes"]
    out_dir = lib / "inspection" / "vision"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("batch-*.json"):
        stale.unlink()

    batches = []
    for start in range(0, len(keyframes), args.batch_size):
        chunk = []
        for offset, kf in enumerate(keyframes[start:start + args.batch_size]):
            chunk.append({"n": start + offset + 1, "path": kf["frame"], "timestamp": kf["formatted_timestamp"]})
        batches.append(chunk)
    if args.limit:
        batches = batches[:args.limit]

    print(f"inspecting {len(keyframes)} keyframes in {len(batches)} batches with {args.provider}/{args.model}", flush=True)
    failures = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_batch, lib, batch, out_dir, args.model, args.provider) for batch in batches]
        for i, fut in enumerate(futures, 1):
            result = fut.result()
            (out_dir / f"{result['batch']}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            if "error" in result:
                failures += 1
                print(f"[{i}/{len(batches)}] {result['batch']} FAILED", flush=True)
            else:
                print(f"[{i}/{len(batches)}] {result['batch']} ok ({len(result['frames'])} frames)", flush=True)
    print(f"done: {len(batches) - failures} ok, {failures} failed")
    sys.exit(0 if failures == 0 else 1)


if __name__ == "__main__":
    main()
