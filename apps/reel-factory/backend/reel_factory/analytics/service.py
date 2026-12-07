"""Analytics and learning engine: observed baselines, pattern analysis, experiment suggestions.

Strictly separates OBSERVED, ESTIMATED, DERIVED, and UNAVAILABLE metrics.
Never treats missing metrics as zero and never fabricates observed data.
"""
from __future__ import annotations

from statistics import mean, median
from typing import Any

from sqlalchemy.orm import Session

from ..models import AnalyticsSnapshot, ContentIdea, Experiment, HookVariant, Publication


def compute_engagement_rate(
    *,
    reach: int | None,
    views: int | None,
    likes: int | None,
    comments: int | None,
    shares: int | None,
    saves: int | None,
) -> float | None:
    denom = reach if (reach and reach > 0) else (views if (views and views > 0) else None)
    if denom is None:
        return None
    parts = [v for v in (likes, comments, shares, saves) if v is not None]
    if not parts:
        return None
    return round(sum(parts) / denom, 4)


def compute_analytics_summary(db: Session, workspace_id: str | None = None) -> dict[str, Any]:
    """Compute account baselines from OBSERVED snapshots only and generate experiment proposals."""
    snaps = db.query(AnalyticsSnapshot).all()
    observed = [s for s in snaps if s.source_classification == "OBSERVED"]
    non_observed_count = len(snaps) - len(observed)

    if not observed:
        return {
            "observed_count": 0,
            "non_observed_count": non_observed_count,
            "baselines": {
                "classification": "UNAVAILABLE",
                "median_views": None,
                "mean_views": None,
                "median_engagement_rate": None,
                "median_saves": None,
            },
            "patterns": [],
            "experiment_suggestions": [
                {
                    "dimension": "baseline_collection",
                    "hypothesis": "Publish and ingest observed metrics for at least 3 reels before optimizing hook patterns.",
                    "confidence": "insufficient_data",
                }
            ],
        }

    views_vals = [s.views for s in observed if s.views is not None]
    er_vals = [s.engagement_rate for s in observed if s.engagement_rate is not None]
    saves_vals = [s.saves for s in observed if s.saves is not None]

    med_views = round(float(median(views_vals)), 1) if views_vals else None
    mean_views = round(float(mean(views_vals)), 1) if views_vals else None
    med_er = round(float(median(er_vals)), 4) if er_vals else None
    med_saves = round(float(median(saves_vals)), 1) if saves_vals else None

    # Pattern breakdown by selected hook pattern
    pattern_buckets: dict[str, list[int]] = {}
    for snap in observed:
        pub = db.get(Publication, snap.publication_id)
        if not pub or snap.views is None:
            continue
        hook = (
            db.query(HookVariant)
            .filter(HookVariant.idea_id == pub.idea_id, HookVariant.selected.is_(True))
            .first()
        )
        pat = hook.pattern if hook else "unclassified"
        pattern_buckets.setdefault(pat, []).append(snap.views)

    patterns = []
    for pat, vals in sorted(pattern_buckets.items()):
        avg_v = round(float(mean(vals)), 1)
        multiple = round(avg_v / med_views, 2) if med_views and med_views > 0 else None
        patterns.append(
            {
                "dimension": "hook_pattern",
                "value": pat,
                "sample_size": len(vals),
                "mean_views": avg_v,
                "baseline_multiple": multiple,
                "classification": "DERIVED",
            }
        )

    suggestions = []
    if patterns:
        best = max(patterns, key=lambda p: p["mean_views"])
        suggestions.append(
            {
                "dimension": "hook_pattern",
                "hypothesis": (
                    f"Test '{best['value']}' hook pattern against a control pattern over the next 4 reels "
                    f"(observed mean {best['mean_views']} views across n={best['sample_size']}; correlation only, not proven causation)."
                ),
                "confidence": "exploratory" if best["sample_size"] < 5 else "moderate",
            }
        )

    return {
        "observed_count": len(observed),
        "non_observed_count": non_observed_count,
        "baselines": {
            "classification": "DERIVED" if views_vals else "UNAVAILABLE",
            "median_views": med_views,
            "mean_views": mean_views,
            "median_engagement_rate": med_er,
            "median_saves": med_saves,
        },
        "patterns": patterns,
        "experiment_suggestions": suggestions,
    }


def record_experiment_proposal(db: Session, *, workspace_id: str, hypothesis: str, dimension: str, evidence: dict[str, Any]) -> Experiment:
    exp = Experiment(
        workspace_id=workspace_id,
        hypothesis=hypothesis,
        dimension=dimension,
        status="PROPOSED",
        evidence_json=evidence,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp
