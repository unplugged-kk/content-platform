#!/usr/bin/env python3
"""Reconstruct a scrolled prompt from consecutive frames, verbatim.

The deck shows one long prompt while the presenter scrolls, so no single frame holds
all of it. Each frame is transcribed by a vision model, then the windows are stitched
in time order with overlap detection. Where two windows share no line, the output
records `<<POSSIBLE GAP>>` instead of inventing text.

Output: inspection/prompt/frames-NNN.json (raw per batch), inference prompt-reconstruction.json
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

PROMPT = """This is one frame of a screen recording where a long text prompt is being scrolled inside a code panel.

Transcribe ONLY the prompt/code panel text that is visible in this frame, line by line, in top-to-bottom order, exactly as written. Do not summarise. Do not transcribe navigation chrome, browser tabs, buttons, or the presenter.

Return JSON only: {"lines":["line 1","line 2"],"partial_first_line":true|false,"partial_last_line":true|false}
Use partial_first_line/partial_last_line = true when the visible panel cuts a line at the top or bottom edge."""


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def call(pi: str, provider: str, model: str, frames: list[dict], lib: Path) -> dict:
    listing = "\n".join(f"- {f['path']}" for f in frames)
    prompt = PROMPT + f"\n\nOne result object per frame, in this order, as a JSON array:\n{listing}"
    args = [pi, "-p", "--provider", provider, "--model", model, "--no-session", prompt]
    args += [f"@{lib / f['path']}" for f in frames]
    proc = subprocess.run(args, capture_output=True, text=True)
    raw = (proc.stdout or proc.stderr).strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        raw = raw[4:] if raw.startswith("json") else raw
    start, end = raw.find("["), raw.rfind("]")
    if start >= 0 and end > start:
        try:
            parsed = json.loads(raw[start:end + 1])
            return {"frames": [{"timestamp": f["timestamp"], "path": f["path"], "result": r} for f, r in zip(frames, parsed)]}
        except Exception:
            pass
    return {"timestamp": frames[0]["timestamp"], "error": "unparsable", "raw": raw[:2000]}


def stitch(windows: list[list[str]]) -> tuple[list[str], int]:
    out: list[str] = []
    gaps = 0
    for lines in windows:
        lines = [l.rstrip() for l in lines if l.strip()]
        if not lines:
            continue
        if not out:
            out.extend(lines)
            continue
        best = 0
        for k in range(min(len(out), len(lines)), 0, -1):
            if [norm(x) for x in out[-k:]] == [norm(x) for x in lines[:k]]:
                best = k
                break
        if best == 0:
            gaps += 1
            out.append("<<POSSIBLE GAP>>")
            out.extend(lines)
        else:
            out.extend(lines[best:])
    return out, gaps


def windows_from(results: list[dict]) -> list[list[str]]:
    """Drop edge lines a scrolling window cut in half, then keep the rest as one window."""
    windows: list[list[str]] = []
    for result in results:
        for entry in result.get("frames", []):
            payload = entry.get("result")
            if not isinstance(payload, dict):
                continue
            lines = list(payload.get("lines") or [])
            if payload.get("partial_first_line") and len(lines) > 1:
                lines = lines[1:]
            if payload.get("partial_last_line") and len(lines) > 1:
                lines = lines[:-1]
            windows.append(lines)
    return windows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("library", nargs="?", default=".")
    ap.add_argument("--start", default="23:14", help="First timestamp, mm:ss")
    ap.add_argument("--end", default="23:32")
    ap.add_argument("--provider", default="deepseek")
    ap.add_argument("--model", default="deepseek/deepseek-flash")
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--reuse", action="store_true", help="Re-stitch from existing batch files, no vision calls")
    ap.add_argument("--out-dir", default="inspection/prompt", help="Batch output directory")
    args = ap.parse_args()
    reuse = args.reuse

    lib = Path(args.library).resolve()
    pi = shutil.which("pi") or "pi"

    def secs(t: str) -> float:
        m, s = t.split(":")
        return int(m) * 60 + float(s)

    lo, hi = secs(args.start), secs(args.end)
    manifest = json.loads((lib / "frame-manifest.json").read_text(encoding="utf-8"))
    picked = [
        {"timestamp": fr["formatted_timestamp"], "path": fr["file"]}
        for fr in manifest["frames"] if lo <= fr["timestamp_seconds"] <= hi
    ]

    out_dir = lib / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    batches = [picked[i:i + args.batch_size] for i in range(0, len(picked), args.batch_size)]
    print(f"{len(picked)} frames in {len(batches)} batches ({args.start}-{args.end})", flush=True)

    results = []
    if reuse:
        for path in sorted(out_dir.glob("frames-*.json")):
            results.append(json.loads(path.read_text(encoding="utf-8")))
        print(f"reusing {len(results)} existing batch files, no vision calls", flush=True)
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(call, pi, args.provider, args.model, b, lib) for b in batches]
            for i, fut in enumerate(futures, 1):
                result = fut.result()
                (out_dir / f"frames-{i:03d}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                results.append(result)
                print(f"[{i}/{len(batches)}]", flush=True)

    windows = windows_from(results)
    stitched, gaps = stitch(windows)
    payload = {
        "reconstruction": {
            "method": "per-frame vision transcription of a scrolled panel, stitched in time order with exact-suffix/prefix overlap detection",
            "window": [args.start, args.end],
            "frames_used": len(picked),
            "windows": len(windows),
            "gaps": gaps,
            "model": f"{args.provider}/{args.model}",
        },
        "lines": stitched,
    }
    (lib / "inspection" / "prompt-reconstruction.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"stitched {len(stitched)} lines, {gaps} possible gaps -> inspection/prompt-reconstruction.json")


if __name__ == "__main__":
    main()
