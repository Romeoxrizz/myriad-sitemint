"""Scoring formula tests."""
from __future__ import annotations

from app.scoring import compute_scores, grade_for, normalize_weights, score_counts


def test_perfect_score():
    result = compute_scores([], {"seo": 1, "performance": 1, "accessibility": 1, "security": 1, "technical": 1})
    assert result["overall"]["score"] == 100.0
    assert result["overall"]["grade"] == "A+"
    assert all(c["score"] == 100.0 for c in result["categories"].values())


def test_single_high_deduction():
    issues = [{"rule_id": "seo-h1-missing", "category": "seo", "severity": "high", "resolved": False}]
    result = compute_scores(issues, {"seo": 1, "performance": 0, "accessibility": 0, "security": 0, "technical": 0})
    assert result["categories"]["seo"]["score"] == 88.0
    assert result["overall"]["score"] == 88.0


def test_repeat_rule_diminishes():
    issues = [
        {"rule_id": "a11y-img-alt-missing", "category": "accessibility", "severity": "high", "resolved": False},
        {"rule_id": "a11y-img-alt-missing", "category": "accessibility", "severity": "high", "resolved": False},
        {"rule_id": "a11y-img-alt-missing", "category": "accessibility", "severity": "high", "resolved": False},
    ]
    result = compute_scores(issues, {"seo": 0, "performance": 0, "accessibility": 1, "security": 0, "technical": 0})
    # 12 * (1 + 0.35 + 0.35) = 20.4
    assert result["categories"]["accessibility"]["score"] == 79.6
    assert result["categories"]["accessibility"]["deductions"][0]["count"] == 3


def test_resolved_issues_do_not_deduct():
    issues = [{"rule_id": "seo-h1-missing", "category": "seo", "severity": "high", "resolved": True}]
    result = compute_scores(issues)
    assert result["categories"]["seo"]["score"] == 100.0


def test_floor_at_zero_and_weights():
    issues = [{"rule_id": f"r{i}", "category": "technical", "severity": "critical", "resolved": False} for i in range(6)]
    result = compute_scores(issues, {"seo": 0.5, "performance": 0.5, "accessibility": 0, "security": 0, "technical": 0})
    assert result["categories"]["technical"]["score"] == 0.0
    assert result["overall"]["score"] == 100.0
    assert result["overall"]["weights"]["seo"] == 0.5


def test_weights_normalized():
    w = normalize_weights({"seo": 2, "performance": 1, "accessibility": 1, "security": 0, "technical": 0})
    assert abs(sum(w.values()) - 1.0) < 0.01
    assert w["seo"] == 0.5
    assert normalize_weights(None)["seo"] == 0.25
    assert normalize_weights({"seo": 0, "performance": 0, "accessibility": 0, "security": 0, "technical": 0})["seo"] == 0.2


def test_grades():
    assert grade_for(100) == "A+"
    assert grade_for(92) == "A"
    assert grade_for(80) == "B"
    assert grade_for(70) == "C"
    assert grade_for(60) == "D"
    assert grade_for(10) == "F"


def test_counts():
    issues = [
        {"severity": "high"}, {"severity": "high"}, {"severity": "low"}, {"severity": "informational"},
    ]
    assert score_counts(issues) == {"critical": 0, "high": 2, "medium": 0, "low": 1, "informational": 1}
