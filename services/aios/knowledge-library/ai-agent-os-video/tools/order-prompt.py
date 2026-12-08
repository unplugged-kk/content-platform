#!/usr/bin/env python3
"""Order the reconstructed prompt by its own STEP headings and drop scroll repeats.

The presenter scrolls both forwards and backwards in the captured window, so a pure
time-order stitch duplicates whole sections. Every section is instead keyed by the
headings the prompt itself carries ("STEP 4: DATA MODEL"), lines are deduplicated inside
a section, and sections are emitted in numeric order. Steps that never appear are
reported as missing rather than filled in.

Input: inspection/prompt/frames-*.json, frame-manifest.json
Output: inspection/prompt-ordered.json and prompt-verbatim.md
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HEAD = re.compile(r"^(ROLE AND OPERATING RULES|STEP \d+[:.].*|ACCEPTANCE CRITERIA|THE 8 GATES)\s*$")
STEP_NUM = re.compile(r"^STEP (\d+)")

# Lines that are plainly design-system rules, sitting under a heading whose glyphs are cut off
# at the panel edge. Matched literally, so this moves nothing else. Do not name this section
# "STEP 5": a second vision pass invented exactly that label on frame_002805, and both the OCR
# index and a targeted re-read show the third heading there is cut off and illegible.
DESIGN_FRAGMENTS = (
    "orange for anything waiting on the member",
    "no green anywhere",
    "real brand logos",
    "self hosted fonts",
    "tabular numbers on stats",
    "signature motion moment",
    "every empty screen says what to do next",
    "every button says what it does",
    "brand logos for every engine",
    "hosted fonts, tabular numbers",
)
DESIGN_SECTION = "UNLABELLED SECTION: DESIGN SYSTEM (heading illegible; sits between STEP 4 and STEP 6)"


def norm(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip().lower())


def key(line: str) -> str:
    """Whitespace-free key, so a wrapped view and a joined view of one sentence collide."""
    return re.sub(r"\s+", "", line).lower()


def main(dirs: list[str]) -> None:
    lib = Path(".").resolve()
    windows: list[list[str]] = []
    for path in sorted(p for d in dirs for p in (lib / d).glob("frames-*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        for entry in payload.get("frames", []):
            result = entry.get("result")
            if not isinstance(result, dict):
                continue
            lines = list(result.get("lines") or [])
            if result.get("partial_first_line") and len(lines) > 1:
                lines = lines[1:]
            if result.get("partial_last_line") and len(lines) > 1:
                lines = lines[:-1]
            windows.append(lines)

    sections: dict[str, list[str]] = {}
    order: list[str] = []
    current = "PROLOGUE"

    def add(section: str, text: str) -> None:
        bucket = sections.setdefault(section, [])
        if section not in order:
            order.append(section)
        new_key = key(text)
        if not new_key:
            return
        for index, existing in enumerate(bucket):
            old_key = key(existing)
            if new_key == old_key:
                return
            if new_key in old_key:
                return
            if old_key in new_key:
                bucket[index] = text
                return
        bucket.append(text)

    for lines in windows:
        for line in lines:
            text = " ".join(line.split())
            if not text:
                continue
            if HEAD.match(text):
                current = text
                if current not in order:
                    order.append(current)
                continue
            if any(text.lower().startswith(k) for k in DESIGN_FRAGMENTS):
                add(DESIGN_SECTION, text)
                continue
            add(current, text)

    def rank(name: str) -> tuple[float, str]:
        if name == "PROLOGUE":
            return (0, name)
        if name.startswith("UNLABELLED"):
            return (4.5, name)
        m = STEP_NUM.match(name)
        if m:
            return (int(m.group(1)), name)
        if name == "ROLE AND OPERATING RULES":
            return (0, name)
        if "GATES" in name:
            return (50, name)
        if name == "ACCEPTANCE CRITERIA":
            return (60, name)
        return (99, name)

    ordered = sorted(sections, key=rank)
    for name in ordered:
        kept: list[str] = []
        keys = [key(l) for l in sections[name]]
        for index, line in enumerate(sections[name]):
            own = keys[index]
            if any(own != other and own in other for other in keys):
                continue
            kept.append(line)
        sections[name] = kept
    numbers = sorted({int(STEP_NUM.match(n).group(1)) for n in sections if STEP_NUM.match(n)})
    missing_steps = [n for n in range(1, (numbers[-1] if numbers else 0) + 1) if n not in numbers]

    out = {
        "sections": [{"heading": name, "lines": sections[name]} for name in ordered],
        "steps_found": numbers,
        "steps_missing": missing_steps,
        "windows_used": len(windows),
        "source_dirs": dirs,
        "lines_total": sum(len(v) for v in sections.values()),
        "note": "Lines are exactly as transcribed from frames; duplicated scroll views are collapsed. Missing steps were never legible in the captured frames at 2 FPS.",
    }
    (lib / "inspection" / "prompt-ordered.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    md = ["# Extracted prompt (verbatim, from the video frames)", "",
          f"Reconstructed from {len(windows)} frames captured at 2 FPS between 23:14 and 23:31.",
          f"Steps found: {numbers}. Steps never legible: {missing_steps if missing_steps else 'none'}.",
          "Repetitions caused by scrolling back and forth are collapsed; wording is unchanged.", ""]
    for section in out["sections"]:
        md.append(f"## {section['heading']}")
        md.append("")
        md.extend(section["lines"])
        md.append("")
    (lib / "prompt-verbatim.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(ordered)} sections, {out['lines_total']} lines, steps {numbers}, missing {missing_steps}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Order the recovered prompt by its own STEP headings.")
    ap.add_argument("--dirs", default="inspection/prompt",
                    help="Comma separated batch dirs; passes are unioned (default: inspection/prompt)")
    main([d.strip() for d in ap.parse_args().dirs.split(",") if d.strip()])
