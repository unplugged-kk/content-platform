---
name: hook-generation
version: 1.0.0
description: Generate multi-pattern opening hooks with diagnostic editorial scoring (never virality prediction).
compatibility: [claude-code, codex, cursor, pi]
licence: ORIGINAL
---

# Hook Generation Skill

## Inputs
- `title`: Core topic or idea title.
- `core_angle`: Strategy brief angle for the target audience.

## Outputs
- 3+ hook variants across distinct narrative patterns (`contrarian_fix`, `cost_of_inaction`, `direct_blueprint`).
- Diagnostic rubric scores (`specificity`, `clarity`, `frontload`, `tension`) and concrete `weaknesses`.

## Guardrails
- Never open with filler greetings ("Hey guys", "Stop scrolling").
- Never present diagnostic scores as predictions of virality or reach.
