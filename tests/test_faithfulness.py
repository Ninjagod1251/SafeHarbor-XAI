
from safeharbor.faithfulness import (
    extract_numbers,
    evidence_numbers,
    validate_response,
)


FINDING = {
    "field": "age",
    "value": 94,
    "rule": "hipaa_age_90",
    "citation": "45 CFR 164.514(b)(2)(i)(C)",
    "allowed": "90+",
    "rule_text": (
        "Ages over 89 must be grouped as 90 or older."
    ),
    "trace": [
        "Exit: (3) field(p_planted01, age, 94)",
        "Exit: (2) age_threshold(89)",
        "Exit: (2) 94>89",
    ],
}


def valid_response():
    return {
        "field": "age",
        "value": 94,
        "rule": "hipaa_age_90",
        "citation": FINDING["citation"],
        "allowed": "90+",
        "reason": "The patient's age of 94 exceeds 89.",
    }


def test_valid_response():
    result = validate_response(
        valid_response(), FINDING
    )

    assert result["passed"] is True
    assert result["issues"] == []


def test_wrong_field():
    response = valid_response()
    response["field"] = "birth_date"

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["field"] is False


def test_wrong_value():
    response = valid_response()
    response["value"] = 89

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["value"] is False


def test_wrong_rule():
    response = valid_response()
    response["rule"] = "hipaa_dates"

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["rule"] is False


def test_wrong_citation():
    response = valid_response()
    response["citation"] = "45 CFR 164.514(b)(2)(i)(B)"

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["citation"] is False


def test_wrong_correction():
    response = valid_response()
    response["allowed"] = "removed"

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["allowed"] is False


def test_unsupported_number():
    response = valid_response()
    response["reason"] = "The patient is 97 years old."

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["unsupported_numbers"] == ["97"]


def test_trace_metadata_excluded():
    known = evidence_numbers(FINDING)

    assert "94" in known
    assert "89" in known
    assert "3" not in known
    assert "2" not in known
    assert "01" not in known


def test_leading_zeros_preserved():
    assert extract_numbers("000") == {"000"}
    assert extract_numbers("000") != extract_numbers("0")


def test_missing_reason():
    response = valid_response()
    del response["reason"]

    result = validate_response(response, FINDING)

    assert result["passed"] is False
    assert result["checks"]["reason_present"] is False


def test_invalid_response():
    result = validate_response("Invalid JSON object", FINDING)

    assert result["passed"] is False
