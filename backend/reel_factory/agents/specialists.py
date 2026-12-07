"""Specialist agents for Reel Factory's content intelligence and editorial pipeline."""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from .base import execute_agent

SLOP_PHRASES = (
    "delve",
    "game-changer",
    "unlock your potential",
    "in today's fast-paced world",
    "stop scrolling",
    "hey guys",
    "let's dive in",
)


def run_research_agent(db: Session, *, idea_id: str, title: str, raw_input: str, run_id: str | None = None) -> dict[str, Any]:
    """Extract structured research notes, separating observed facts from assumptions."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        sentences = [s.strip() for s in re.split(r"[.!?]+", inp["raw_input"]) if s.strip()]
        sources = [
            {
                "title": f"Creator Brief: {inp['title']}",
                "url": None,
                "source_kind": "observed_fact",
                "summary": sentences[0] if sentences else inp["raw_input"],
                "verified": True,
            },
            {
                "title": f"Audience Framing Hypothesis: {inp['title']}",
                "url": None,
                "source_kind": "assumption",
                "summary": f"Short-form viewers respond better when '{inp['title']}' opens with a concrete problem statement rather than a greeting.",
                "verified": False,
            },
        ]
        if len(sentences) > 1:
            sources.append(
                {
                    "title": "Supporting Point from Input",
                    "url": None,
                    "source_kind": "observed_fact",
                    "summary": sentences[1],
                    "verified": True,
                }
            )
        return {"sources": sources, "freshness_note": "Grounded in creator intake; attach external citations before factual claims."}

    return execute_agent(
        db,
        agent_name="ResearchAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={"title": title, "raw_input": raw_input},
        fn=_work,
    )


def run_strategy_agent(
    db: Session,
    *,
    idea_id: str,
    title: str,
    raw_input: str,
    niche: str,
    audience: str,
    evidence_ids: list[str],
    run_id: str | None = None,
) -> dict[str, Any]:
    """Translate idea + creator profile + research evidence into a ContentBrief."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        points = [s.strip() for s in re.split(r"[.!?\n]+", inp["raw_input"]) if len(s.strip()) > 6][:3]
        if not points:
            points = [inp["title"]]
        return {
            "core_angle": f"Practical breakdown of {inp['title']} tailored for {inp['audience']} in {inp['niche']}.",
            "audience_need": f"Give {inp['audience']} one concrete takeaway they can apply immediately.",
            "key_points": points,
            "recommended_format": "vertical_explainer_9x16",
            "evidence_ids": inp["evidence_ids"],
        }

    return execute_agent(
        db,
        agent_name="StrategyAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={
            "title": title,
            "raw_input": raw_input,
            "niche": niche,
            "audience": audience,
            "evidence_ids": evidence_ids,
        },
        fn=_work,
    )


def score_hook_diagnostics(hook_text: str) -> dict[str, Any]:
    """Diagnostic hook analysis identifying editorial weaknesses (never a virality prediction)."""
    lower = hook_text.lower().strip()
    words = hook_text.split()
    weaknesses: list[str] = []

    specificity = 80
    if not any(ch.isdigit() for ch in hook_text) and len(words) < 7:
        specificity -= 20
        weaknesses.append("Add a concrete number, artifact, or specific outcome.")

    clarity = 88 if 6 <= len(words) <= 16 else 65
    if len(words) > 18:
        weaknesses.append("Too wordy for the first 2.5 seconds; tighten under 15 words.")

    frontload = 90
    if lower.startswith(("hey ", "hello ", "today ", "in this video")):
        frontload = 20
        weaknesses.append("Dealbreaker: opens with a filler greeting instead of the core tension.")

    tension = 82 if any(w in lower for w in ("mistake", "wrong", "never", "why", "cost", "stop", "actually", "truth", "instead")) else 68
    if tension < 75:
        weaknesses.append("Increase contrast or tension so viewers know what is at stake.")

    for phrase in SLOP_PHRASES:
        if phrase in lower:
            frontload = max(10, frontload - 30)
            weaknesses.append(f"Contains cliché/slop phrase: '{phrase}'.")

    diagnostic_score = round((specificity + clarity + frontload + tension) / 4.0, 1)
    return {
        "diagnostic_score": diagnostic_score,
        "dimensions": {
            "specificity": specificity,
            "clarity": clarity,
            "frontload": frontload,
            "tension": tension,
        },
        "weaknesses": weaknesses,
        "disclaimer": "Diagnostic editorial rubric only — not a prediction of reach or virality.",
    }


def run_hook_agent(db: Session, *, idea_id: str, title: str, core_angle: str, run_id: str | None = None) -> dict[str, Any]:
    """Generate multiple hook variants across distinct narrative patterns with weakness diagnostics."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        topic = inp["title"].strip().rstrip(".")
        candidates = [
            ("contrarian_fix", f"Most teams get {topic} backwards — here is the 3-step fix that actually holds up."),
            ("cost_of_inaction", f"One hidden mistake in {topic} wastes hours every week. Fix it in 30 seconds."),
            ("direct_blueprint", f"Here is the exact workflow for {topic}, from raw idea to verified output."),
        ]
        hooks = []
        for pattern, text in candidates:
            diag = score_hook_diagnostics(text)
            hooks.append({"pattern": pattern, "text": text, **diag})
        hooks.sort(key=lambda h: h["diagnostic_score"], reverse=True)
        return {"hooks": hooks}

    return execute_agent(
        db,
        agent_name="HookAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={"title": title, "core_angle": core_angle},
        fn=_work,
    )


def run_script_agent(
    db: Session,
    *,
    idea_id: str,
    title: str,
    hook_text: str,
    key_points: list[str],
    target_duration_sec: int = 30,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Produce a structured, timed vertical video script (~2.5 words/sec pacing)."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        pts = inp["key_points"] or [inp["title"]]
        context_text = f"When you build {inp['title']}, speed without verification breaks trust."
        main_message = " ".join(
            f"Step {idx + 1}: {pt.rstrip('.')}." for idx, pt in enumerate(pts[:3])
        )
        cta_text = "Save this breakdown and test one change on your next reel."

        beats = [
            {
                "index": 1,
                "label": "Hook",
                "start_sec": 0.0,
                "duration_sec": 4.0,
                "on_screen_text": inp["hook_text"],
                "narration": inp["hook_text"],
                "visual_direction": "Bold kinetic headline, high contrast, center safe-zone.",
            },
            {
                "index": 2,
                "label": "Context",
                "start_sec": 4.0,
                "duration_sec": 5.0,
                "on_screen_text": "Why this matters",
                "narration": context_text,
                "visual_direction": "Clean typographic card with accent rule.",
            },
            {
                "index": 3,
                "label": "Core Breakdown",
                "start_sec": 9.0,
                "duration_sec": 8.0,
                "on_screen_text": " / ".join(p[:38] for p in pts[:2]),
                "narration": main_message,
                "visual_direction": "Numbered step cards sliding up within 9:16 safe bounds.",
            },
            {
                "index": 4,
                "label": "CTA",
                "start_sec": 17.0,
                "duration_sec": 4.0,
                "on_screen_text": "Save & test next reel",
                "narration": cta_text,
                "visual_direction": "Minimalist closing card with clear call to action.",
            },
        ]
        full_narration = " ".join(b["narration"] for b in beats)
        est_sec = round(max(12.0, len(full_narration.split()) / 2.5), 1)
        return {
            "hook_text": inp["hook_text"],
            "context_text": context_text,
            "main_message": main_message,
            "cta_text": cta_text,
            "beats": beats,
            "full_narration": full_narration,
            "estimated_duration_sec": est_sec,
        }

    return execute_agent(
        db,
        agent_name="ScriptAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={
            "title": title,
            "hook_text": hook_text,
            "key_points": key_points,
            "target_duration_sec": target_duration_sec,
        },
        fn=_work,
    )


def run_editorial_critic_agent(
    db: Session,
    *,
    idea_id: str,
    script_payload: dict[str, Any],
    source_count: int,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Independent editorial critic evaluating script quality and suggesting concrete revisions."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        narration = inp["script_payload"].get("full_narration", "")
        hook = inp["script_payload"].get("hook_text", "")
        cta = inp["script_payload"].get("cta_text", "")
        words = narration.split()

        issues: list[str] = []
        suggestions: list[str] = []

        if len(words) < 15:
            issues.append("Script is very short; may lack concrete value.")
            suggestions.append("Add a specific example or measurable step.")
        if len(words) > 200:
            issues.append("Script exceeds typical 60-second short-form narration budget.")
            suggestions.append("Trim filler clauses to stay under 150 words.")
        if not cta.strip():
            issues.append("Missing closing CTA.")
            suggestions.append("Add a single low-friction closing prompt.")
        if inp["source_count"] == 0:
            issues.append("No attached research sources.")
            suggestions.append("Attach at least one observed source or mark claims illustrative.")

        lower = narration.lower()
        found_slop = [p for p in SLOP_PHRASES if p in lower]
        if found_slop:
            issues.append(f"AI-slop phrases detected: {', '.join(found_slop)}")
            suggestions.append("Rewrite flagged phrases in plain spoken language.")

        hook_diag = score_hook_diagnostics(hook)
        score = max(0.0, min(100.0, round(hook_diag["diagnostic_score"] - 10 * len(issues), 1)))
        verdict = "PASS" if not issues else ("WARN" if len(issues) <= 2 else "REVISE")
        return {
            "verdict": verdict,
            "editorial_score": score,
            "issues": issues,
            "suggestions": suggestions,
            "disclaimer": "Independent editorial quality rubric — identifies weaknesses, does not predict virality.",
        }

    return execute_agent(
        db,
        agent_name="EditorialCriticAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={"script_payload": script_payload, "source_count": source_count},
        fn=_work,
    )


def run_visual_director_agent(
    db: Session,
    *,
    idea_id: str,
    beats: list[dict[str, Any]],
    palette: dict[str, Any],
    run_id: str | None = None,
) -> dict[str, Any]:
    """Translate script beats into a renderer-neutral storyboard respecting 9:16 safe zones."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        scenes = []
        for idx, beat in enumerate(inp["beats"], start=1):
            scenes.append(
                {
                    "scene_number": idx,
                    "label": beat.get("label", f"Scene {idx}"),
                    "duration_sec": float(beat.get("duration_sec", 4.0)),
                    "headline": beat.get("on_screen_text", "")[:90],
                    "narration": beat.get("narration", ""),
                    "transition": "cut" if idx == 1 else "fade",
                    "background_hex": inp["palette"].get("bg", "#0F172A"),
                    "text_hex": inp["palette"].get("fg", "#F8FAFC"),
                    "accent_hex": inp["palette"].get("accent", "#38BDF8"),
                    "safe_zone": {"top_px": 220, "bottom_px": 460, "left_px": 72, "right_px": 190},
                }
            )
        return {"visual_style": "kinetic_typography", "safe_zone_profile": "instagram_reels_9x16_v1", "scenes": scenes}

    return execute_agent(
        db,
        agent_name="VisualDirectorAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={"beats": beats, "palette": palette},
        fn=_work,
    )


def run_caption_agent(
    db: Session,
    *,
    idea_id: str,
    title: str,
    hook_text: str,
    cta_text: str,
    niche: str,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Generate a natural social caption with 125-char fold preview and lint report."""

    def _work(inp: dict[str, Any]) -> dict[str, Any]:
        niche_tags = [
            "#" + re.sub(r"[^a-z0-9]", "", w.lower())
            for w in inp["niche"].split()[:3]
            if re.sub(r"[^a-z0-9]", "", w.lower())
        ]
        hashtags = list(dict.fromkeys([*niche_tags, "#reels", "#contentcreation"]))[:5]
        body = f"{inp['hook_text']}\n\n{inp['cta_text']}\n\n{' '.join(hashtags)}".strip()
        preview_125 = body.replace("\n", " ")[:125]
        warnings: list[str] = []
        if len(body) > 2200:
            warnings.append("Caption exceeds Instagram 2,200 character limit.")
        if len(hashtags) > 5:
            warnings.append("Keep hashtags focused (<= 5).")
        for phrase in SLOP_PHRASES:
            if phrase in body.lower():
                warnings.append(f"Caption contains cliché phrase: '{phrase}'.")
        return {
            "body": body,
            "preview_first_125": preview_125,
            "hashtags": hashtags,
            "disclosure": None,
            "lint_report": {
                "char_count": len(body),
                "hashtag_count": len(hashtags),
                "passed": len(warnings) == 0,
                "warnings": warnings,
            },
        }

    return execute_agent(
        db,
        agent_name="CaptionAgent",
        run_id=run_id,
        idea_id=idea_id,
        inputs={"title": title, "hook_text": hook_text, "cta_text": cta_text, "niche": niche},
        fn=_work,
    )
