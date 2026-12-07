#!/usr/bin/env python3
"""Pick the frames whose on-screen text actually changed.

Uses the Apple Vision OCR index (ocr-all.jsonl) rather than pixel diff alone, so
every distinct screen state survives even when the layout barely moves, and a
long static shot still gets one keyframe per --max-gap seconds.

Output: ocr-keyframes.json  {"keyframes":[{index, timestamp_seconds, formatted_timestamp,
        frame, similarity_prev, ocr_text, tokens}]}
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'._-]+")


def tokens(lines: list[str]) -> set[str]:
    out: set[str] = set()
    for line in lines:
        out.update(w.lower() for w in WORD.findall(line))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("library", nargs="?", default=".")
    ap.add_argument("--similarity", type=float, default=0.75, help="Keep a frame when token overlap with the last kept frame is below this")
    ap.add_argument("--max-gap", type=float, default=20.0, help="Always keep a keyframe at least this many seconds after the previous one")
    ap.add_argument("--min-words", type=int, default=3)
    args = ap.parse_args()

    root = Path(args.library)
    manifest = json.loads((root / "frame-manifest.json").read_text(encoding="utf-8"))
    frames = manifest["frames"]

    kept: list[dict] = []
    last_tokens: set[str] = set()
    last_ts = -1e9
    for fr in frames:
        ocr_path = root / "ocr" / (Path(fr["file"]).stem + ".json")
        if not ocr_path.exists():
            continue
        payload = json.loads(ocr_path.read_text(encoding="utf-8"))
        texts = [line["text"] for line in payload.get("lines", []) if line.get("confidence", 0) >= 0.4]
        cur = tokens(texts)
        if len(cur) < args.min_words:
            continue
        if not last_tokens:
            similarity = 0.0
        else:
            similarity = len(cur & last_tokens) / max(1, len(cur | last_tokens))
        ts = fr["timestamp_seconds"]
        if similarity < args.similarity or ts - last_ts >= args.max_gap:
            kept.append({
                "index": fr["index"],
                "timestamp_seconds": ts,
                "formatted_timestamp": fr["formatted_timestamp"],
                "frame": fr["file"],
                "similarity_prev": round(similarity, 3),
                "tokens": len(cur),
                "ocr_text": texts,
            })
            last_tokens = cur
            last_ts = ts

    out = {
        "selection": {
            "rule": f"keep frame when OCR token Jaccard < {args.similarity} vs last kept, or when >= {args.max_gap}s since last kept",
            "min_words": args.min_words,
            "source_frames": len(frames),
            "keyframes": len(kept),
            "ocr_engine": "macOS Vision VNRecognizeTextRequest (accurate, languageCorrection off)",
        },
        "keyframes": kept,
    }
    (root / "ocr-keyframes.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"{len(frames)} frames -> {len(kept)} text keyframes")


if __name__ == "__main__":
    main()
