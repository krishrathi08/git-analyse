import pytest

from app.agents import validation
from app.agents.schemas import AgentOutput, FindingItem


GOOD = (
    '{"score": 70, "findings": [{"file": "a.py", "reason": "eval on user input",'
    ' "evidence_snippet": "eval(x)", "severity": "high", "confidence": 0.9}],'
    ' "flagged_files": ["a.py"], "recommendations": ["Remove eval"]}'
)


def test_finding_schema_rejects_bad_severity_and_confidence():
    with pytest.raises(ValueError):
        FindingItem(file="a", reason="valid reason", evidence_snippet="abc", severity="urgent", confidence=0.5)
    with pytest.raises(ValueError):
        FindingItem(file="a", reason="valid reason", evidence_snippet="abc", severity="low", confidence=1.5)
    with pytest.raises(ValueError):
        AgentOutput(score=101)


def test_extract_json_object_from_chatty_output():
    assert validation._extract_json_object('Sure! ```json\n{"a": 1}\n``` done') == {"a": 1}
    assert validation._extract_json_object("no json here") is None
    assert validation._extract_json_object("{not valid json}") is None


def test_validated_call_retries_then_succeeds(monkeypatch):
    replies = iter(["garbage", '{"score": 500}', GOOD])
    prompts = []

    def fake_llm(prompt, system_prompt, model):
        prompts.append(prompt)
        return next(replies)

    monkeypatch.setattr(validation, "call_llm", fake_llm)
    out = validation.run_validated_agent_call("analyse", "sys", None, max_retries=2)
    assert out["score"] == 70 and out["findings"][0]["severity"] == "high"
    assert prompts[0] == "analyse"
    assert all(p.endswith(validation.REPAIR_SUFFIX) for p in prompts[1:])


def test_validated_call_falls_back_after_retries(monkeypatch):
    calls = []
    monkeypatch.setattr(validation, "call_llm", lambda **kw: calls.append(kw) or "nope")
    out = validation.run_validated_agent_call("analyse", "sys", None, max_retries=1)
    assert len(calls) == 2
    assert out["score"] == 40 and out["findings"] == []
    assert "invalid LLM output" in out["recommendations"][0]
