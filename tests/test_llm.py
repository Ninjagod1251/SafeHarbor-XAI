import json
from safeharbor import llm


# Synthetic Prolog finding used for explanation testing.
FINDING = {
    "field": "age",
    "value": 94,
    "rule": "hipaa_age_90",
    "rule_text": (
        "Ages over 89 must be grouped as 90 or older."
    ),
    "citation": "45 CFR 164.514(b)(2)(i)(C)",
    "allowed": "90+",
    "trace": [
        "age(patient101, 94)",
        "94 > 89"
    ]
}


def test_template_explanation():
    result = llm.explain(FINDING, provider="template")

    assert result["provider"] == "template"
    assert "94" in result["text"]
    assert "90+" in result["text"]
    assert FINDING["citation"] in result["text"]
    assert result["unsupported"] == []


def test_detect_numerical_hallucination():
    explanation = (
        "The patient is 97 years old. "
        "Replace the age with 90+."
    )

    assert llm.unsupported(explanation, FINDING) == ["97"]


def test_grounded_numbers():
    explanation = (
        "The patient is 94 years old, exceeding "
        "the threshold of 89. Replace the age with 90+."
    )

    assert llm.unsupported(explanation, FINDING) == []


def test_llm_success(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")

    response = {
        "field": FINDING["field"],
        "value": FINDING["value"],
        "rule": FINDING["rule"],
        "citation": FINDING["citation"],
        "allowed": FINDING["allowed"],
        "reason": "The age of 94 exceeds the threshold of 89."
    }

    monkeypatch.setattr(
        llm,
        "_call",
        lambda provider, model, prompt: json.dumps(response)
    )

    result = llm.explain(FINDING, provider="openai")

    assert result["provider"] == "openai:test-model"
    assert response["reason"] in result["text"]
    assert FINDING["citation"] in result["text"]
    assert result["unsupported"] == []
    assert result["verification"]["passed"] is True
    assert result["verification"]["status"] == "passed"

def test_llm_failure_fallback(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")

    def failed_api_call(*args):
        raise RuntimeError("Simulated API failure")

    monkeypatch.setattr(llm, "_call", failed_api_call)

    result = llm.explain(FINDING, provider="openai")

    assert result["provider"].startswith("template")
    assert result["text"] == llm.template(FINDING)
    assert result["unsupported"] == []


def test_llm_error_names_the_error_type(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")

    class AuthenticationError(Exception):
        pass

    def rejected_api_call(*args):
        raise AuthenticationError("invalid x-api-key sk-test-1234")

    monkeypatch.setattr(llm, "_call", rejected_api_call)

    result = llm.explain(FINDING, provider="anthropic")

    issues = " ".join(result["verification"]["issues"])

    assert result["verification"]["status"] == "error"
    assert result["provider"] == "template (LLM call failed)"
    assert result["text"] == llm.template(FINDING)
    assert "AuthenticationError" in issues
    # The dashboard may be on a projector: the exception message,
    # which can echo request details, stays in the server log.
    assert "sk-test-1234" not in issues


def test_unfaithful_response_fallback(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")

    response = {
        "field": FINDING["field"],
        "value": FINDING["value"],
        "rule": FINDING["rule"],
        "citation": FINDING["citation"],
        "allowed": "removed",
        "reason": "The patient's age exceeds 89."
    }

    monkeypatch.setattr(
        llm,
        "_call",
        lambda *args: json.dumps(response)
    )

    result = llm.explain(FINDING, provider="openai")

    assert result["verification"]["passed"] is False
    assert result["verification"]["checks"]["allowed"] is False
    assert result["provider"] == "template (verification failed)"
    assert result["text"] == llm.template(FINDING)


def test_invalid_json_fallback(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")

    monkeypatch.setattr(
        llm,
        "_call",
        lambda *args: "This is not valid JSON."
    )

    result = llm.explain(FINDING, provider="openai")

    assert result["verification"]["passed"] is False
    assert result["verification"]["status"] == "failed"
    assert result["provider"] == "template (invalid LLM response)"
    assert result["text"] == llm.template(FINDING)


def test_template_verification_status():
    result = llm.explain(FINDING, provider="template")

    assert result["provider"] == "template"
    assert result["verification"]["status"] == "not_run"
    assert result["verification"]["passed"] is None
