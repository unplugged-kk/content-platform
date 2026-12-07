#!/usr/bin/env python3
"""Group 2 FPS frames into visual states so inspection covers every change, not every frame.

Reads frames/frame-manifest.json + frames/, writes frame-states.json:
  {"frames":[{"index","timestamp","formatted","diff"}...],
   "scenes":[{"id","start_index","start_timestamp","end_timestamp","frames","peak_diff"}]}

A scene starts whenever the frame differs from its predecessor by more than --threshold
(mean absolute difference on a 64x36 grayscale thumbnail, 0-255 scale).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

SIZE = (64, 36)


def thumb(path: Path) -> Image.Image:
    return Image.open(path).convert("L").resize(SIZE)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("library", help="Knowledge-library video directory")
    ap.add_argument("--threshold", type=float, default=3.0, help="Mean abs diff that starts a new scene")
    ap.add_argument("--max-scenes", type=int, default=0, help="Optional cap for smoke runs")
    args = ap.parse_args()

    root = Path(args.library)
    manifest = json.loads((root / "frame-manifest.json").read_text(encoding="utf-8"))
    frames = manifest["frames"]

    results = []
    scenes = []
    prev = None
    current = None
    for fr in frames:
        path = root / fr["file"]
        if not path.exists():
            continue
        cur = thumb(path)
        diff = 0.0 if prev is None else ImageStat.Stat(ImageChops.difference(prev, cur)).mean[0]
        results.append({
            "index": fr["index"],
            "timestamp_seconds": fr["timestamp_seconds"],
            "formatted_timestamp": fr["formatted_timestamp"],
            "diff": round(diff, 3),
        })
        if current is None or diff > args.threshold:
            current = {
                "id": len(scenes) + 1,
                "start_index": fr["index"],
                "start_timestamp": fr["timestamp_seconds"],
                "start_formatted": fr["formatted_timestamp"],
                "end_timestamp": fr["timestamp_seconds"],
                "end_formatted": fr["formatted_timestamp"],
                "frames": 1,
                "peak_diff": round(diff, 3),
                "frame_file": fr["file"],
            }
            scenes.append(current)
            if args.max_scenes and len(scenes) >= args.max_scenes:
                break
        else:
            current["end_timestamp"] = fr["timestamp_seconds"]
            current["end_formatted"] = fr["formatted_timestamp"]
            current["frames"] += 1
            current["peak_diff"] = max(current["peak_diff"], round(diff, 3))
        prev = cur

    out = {
        "source": manifest["source"],
        "sampling": manifest["sampling"],
        "scene_threshold": args.threshold,
        "thumb_size": list(SIZE),
        "frame_count": len(results),
        "scene_count": len(scenes),
        "scenes": scenes,
        "frames": results,
    }
    (root / "frame-states.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"{len(results)} frames -> {len(scenes)} scenes (threshold {args.threshold})")


if __name__ == "__main__":
    main()
