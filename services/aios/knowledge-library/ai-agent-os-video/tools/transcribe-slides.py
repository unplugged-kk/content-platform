#!/usr/bin/env python3
"""Verbatim transcription of each deck slide, one vision call per slide.

Input: slide-index.raw.json (slide number -> best frame, produced from the OCR index)
Output: <out-dir>/slide-NN.json (default inspection/slides)
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

PROMPT = """This is one slide from a video presentation deck. Transcribe it exactly.

Return JSON only, with these keys:
{"slide_number":"<the NN / 35 or NN / 36 number if visible, else empty>","section":"<the top-left label, e.g. 'NN / PART 03 - THE HUB'>","heading":"<the main headline>","subheading":"<second line if any, else empty>","lines":["every other visible line of text, verbatim, in reading order"],"cards":[{"name":"<card label>","role":"<card description>"}],"footer":"<bottom label if any, else empty>","confidence":"high|medium|low"}

Rules: verbatim only. Never invent, complete or paraphrase a word. If a word is unreadable, write [?]. Keep original capitalisation and punctuation."""


def call(pi: str, provider: str, model: str, image: Path, prompt: str) -> dict:
    proc = subprocess.run(
        [pi, "-p", "--provider", provider, "--model", model, "--no-session", prompt, f"@{image}"],
        capture_output=True, text=True,
    )
    raw = proc.stdout or proc.stderr
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        text = text[4:] if text.startswith("json") else text
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except Exception:
            pass
    return {"error": "unparsable", "raw": raw[:2000]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("library", nargs="?", default=".")
    ap.add_argument("--provider", default="deepseek")
    ap.add_argument("--model", default="deepseek/deepseek-flash")
    ap.add_argument("--only", default="", help="Comma separated slide numbers")
    ap.add_argument("--out-dir", default="inspection/slides", help="Where slide-NN.json files go")
    args = ap.parse_args()

    lib = Path(args.library).resolve()
    pi = shutil.which("pi") or "pi"
    index = json.loads((lib / "slide-index.raw.json").read_text(encoding="utf-8"))
    out_dir = lib / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    wanted = [int(n) for n in args.only.split(",")] if args.only else sorted(int(k) for k in index)
    for number in wanted:
        entry = index.get(str(number))
        if not entry:
            print(f"slide {number}: no frame candidate, skipped")
            continue
        image = lib / entry["frame"]
        result = call(pi, args.provider, args.model, image, PROMPT)
        result["frame"] = entry["frame"]
        result["timestamp"] = entry["timestamp"]
        result["ocr_number_line"] = entry.get("number_line")
        (out_dir / f"slide-{number:02d}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        status = result.get("heading") or result.get("error")
        print(f"slide {number:02d} {entry['timestamp']}: {str(status)[:80]}", flush=True)


if __name__ == "__main__":
    main()
