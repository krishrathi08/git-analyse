from app.agents.synthesizer import (
    _build_deterministic_report,
    _normalize_report_shape,
    build_mega_verdict,
    dedupe_preserve_order,
    generate_fixes,
    generate_summary,
)

DIMS = ("structure", "security", "quality", "testing")


def _dim(score, findings=None, recs=None, flagged=None):
    return {
        "score": score,
        "findings": findings or [],
        "recommendations": recs or [],
        "flagged_files": flagged or [],
    }


def test_dedupe_is_case_insensitive_and_drops_blanks_and_non_strings():
    items = ["Add tests", "add tests ", "", "   ", None, 3, "Use CI"]
    assert dedupe_preserve_order(items) == ["Add tests", "Use CI"]


def test_fixes_prefer_agent_recommendations_and_cap_at_three():
    fixes = generate_fixes(
        _dim(50, recs=["Split app.py"]),
        _dim(50, recs=["Rotate keys", "split app.py"]),
        _dim(50, recs=["Rename helpers"]),
        _dim(50, recs=["Add pytest"]),
    )
    assert fixes == ["Split app.py", "Rotate keys", "Rename helpers"]


def test_fixes_derived_from_finding_keywords():
    fixes = generate_fixes(
        _dim(50),
        _dim(50, findings=[{"reason": "Hardcoded API key in config.py"}]),
        _dim(50),
        _dim(50, findings=["No tests found"]),
    )
    assert fixes == [
        "Move secrets to environment variables",
        "Add high-value tests for authentication, validation, and critical flows",
    ]


def test_fixes_fall_back_to_weakest_dimensions():
    fixes = generate_fixes(_dim(90), _dim(10), _dim(30), _dim(20))
    assert fixes == [
        "Add input validation, secret scanning, and explicit authz checks",
        "Create a baseline test suite for core business flows and error cases",
        "Reduce function complexity and remove duplication in hot paths",
    ]


def test_summary_bands_and_flags():
    assert generate_summary(85, []).startswith("Excellent")
    assert generate_summary(60, []).startswith("Solid")
    assert generate_summary(40, []).startswith("Good foundation")
    assert generate_summary(39, []).startswith("Requires significant")
    text = generate_summary(70, ["Exposed secret in .env", "No tests present", "No CI pipeline"])
    assert "Security hygiene" in text and "Testing is a major gap" in text and "CI/CD" in text


def test_mega_verdict_names_two_weakest_dimensions():
    verdict = build_mega_verdict(45, _dim(80), _dim(20), _dim(70), _dim(30))
    assert "not production-ready" in verdict
    assert "security:20, testing:30" in verdict


def test_deterministic_report_shape_and_score():
    report = _build_deterministic_report(
        structure=_dim(80, flagged=["a.py"]),
        security=_dim(60, flagged=["a.py", "b.py"]),
        quality=_dim(70),
        testing=_dim(51),
        files_analyzed=12,
    )
    assert report["overall_score"] == (80 + 60 + 70 + 51) // 4
    assert report["files_analyzed"] == 12
    assert set(report["dimensions"]) == set(DIMS)
    assert sorted(report["flagged_files"]) == ["a.py", "b.py"]
    assert 1 <= len(report["top_3_fixes"]) <= 3


def test_deterministic_report_handles_missing_agents():
    report = _build_deterministic_report({}, {}, {}, {}, files_analyzed=0)
    assert report["overall_score"] == 0
    assert report["top_3_fixes"]  # never empty


def test_normalize_fills_missing_fields_and_fixes():
    report = _normalize_report_shape({"overall_score": 72, "dimensions": {"security": {"score": 40}}}, 5)
    assert report["files_analyzed"] == 5
    for dim in DIMS:
        assert set(report["dimensions"][dim]) == {"score", "findings", "flagged_files", "recommendations"}
    assert report["top_3_fixes"]
