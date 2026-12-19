"""Transparent, rule-based scoring.

Formula
-------
Each category starts at 100 points. Every unresolved finding deducts points by
severity: critical 25, high 12, medium 6, low 2, informational 0. The first
finding of a rule in a category deducts the full amount; each extra finding for
the same rule deducts 35% of the amount (diminishing returns), so one repeated
template problem does not zero the score. A category score is floored at 0.

The overall score is the weighted average of the five category scores. Default
weights: SEO 0.25, Performance 0.20, Accessibility 0.20, Security 0.20,
Technical 0.15. Weights can be changed per scan and are stored with the result.

Grades: A+ >= 95, A >= 90, B >= 80, C >= 70, D >= 60, F < 60.
"""
from __future__ import annotations

from typing import Any, Iterable

CATEGORIES = ("seo", "performance", "accessibility", "security", "technical")

SEVERITY_DEDUCTION: dict[str, float] = {
    "critical": 25.0,
    "high": 12.0,
    "medium": 6.0,
    "low": 2.0,
    "informational": 0.0,
}

REPEAT_FACTOR = 0.35


def grade_for(score: float) -> str:
    if score >= 95:
        return "A+"
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    if not weights:
        return {"seo": 0.25, "performance": 0.20, "accessibility": 0.20, "security": 0.20, "technical": 0.15}
    clean: dict[str, float] = {}
    for cat in CATEGORIES:
        try:
            val = float(weights.get(cat, 0))
        except (TypeError, ValueError):
            val = 0.0
        clean[cat] = max(0.0, val)
    total = sum(clean.values())
    if total <= 0:
        return {"seo": 0.20, "performance": 0.20, "accessibility": 0.20, "security": 0.20, "technical": 0.20}
    return {k: round(v / total, 4) for k, v in clean.items()}


def compute_scores(issues: Iterable[Any], weights: dict[str, float] | None = None) -> dict[str, Any]:
    """Return category scores, deductions and the weighted overall score.

    `issues` items may be ORM Issue objects or dicts. Resolved issues are
    skipped so the score reflects the remaining work.
    """
    w = normalize_weights(weights)
    by_cat: dict[str, list[tuple[str, str]]] = {c: [] for c in CATEGORIES}
    for issue in issues:
        get = issue.get if isinstance(issue, dict) else (lambda k, obj=issue: getattr(obj, k, None))
        if get("resolved"):
            continue
        cat = get("category")
        if cat in by_cat:
            by_cat[cat].append((str(get("rule_id")), str(get("severity"))))

    cats: dict[str, Any] = {}
    total = 0.0
    for cat in CATEGORIES:
        entries = by_cat[cat]
        counts: dict[tuple[str, str], int] = {}
        for rule_id, severity in entries:
            counts[(rule_id, severity)] = counts.get((rule_id, severity), 0) + 1
        deductions = []
        deduction_total = 0.0
        for (rule_id, severity), count in counts.items():
            base = SEVERITY_DEDUCTION.get(severity, 0.0)
            if base <= 0:
                continue
            deduct = base * (1 + REPEAT_FACTOR * (count - 1))
            deduction_total += deduct
            deductions.append({
                "rule_id": rule_id,
                "severity": severity,
                "count": count,
                "deduction": round(deduct, 2),
            })
        deductions.sort(key=lambda d: d["deduction"], reverse=True)
        score = round(max(0.0, 100.0 - deduction_total), 1)
        cats[cat] = {
            "score": score,
            "grade": grade_for(score),
            "deduction_total": round(min(deduction_total, 100.0), 2),
            "deductions": deductions,
        }
        total += score * w[cat]

    overall_score = round(total, 1)
    return {
        "overall": {"score": overall_score, "grade": grade_for(overall_score), "weights": w},
        "categories": cats,
        "method": "100 minus severity deductions (critical 25, high 12, medium 6, low 2); repeat rule findings deduct 35%; overall is the weighted average.",
    }


def score_counts(issues: Iterable[Any]) -> dict[str, int]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    for issue in issues:
        sev = issue.get("severity") if isinstance(issue, dict) else getattr(issue, "severity", None)
        if sev in counts:
            counts[sev] += 1
    return counts
