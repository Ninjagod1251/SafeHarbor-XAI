
"""Deterministic faithfulness checks for LLM explanations.

Prolog findings are the source of truth.
The LLM must not change the compliance decision.
"""

import re


# Structured claims that must match the Prolog finding.
CLAIM_KEYS = (
    "field",
    "value",
    "rule",
    "citation",
    "allowed",
)


def extract_numbers(text: str) -> set[str]:
    """Extract numbers while preserving leading zeros."""
    return set(re.findall(r"[0-9]+", text))


def evidence_numbers(finding: dict) -> set[str]:
    """Collect numbers supported by the finding."""

    evidence = [
        str(finding.get("value", "")),
        str(finding.get("allowed", "")),
        str(finding.get("rule_text", "")),
    ]

    for line in finding.get("trace", []):

        # Remove Prolog trace depth.
        line = re.sub(
            r"^\s*Exit:\s*\(\d+\)\s*",
            "",
            line
        )

        # Remove internal patient identifiers.
        line = re.sub(
            r"\bp_[A-Za-z0-9_]+\b",
            "",
            line
        )

        # Remove internal rule identifiers.
        rule = finding.get("rule", "")

        if rule:
            line = line.replace(rule, "")

        evidence.append(line)

    return extract_numbers(" ".join(evidence))


def validate_response(response: dict, finding: dict) -> dict:
    """Compare structured LLM claims against Prolog."""

    checks = {}
    issues = []

    if not isinstance(response, dict):
        return {
            "passed": False,
            "checks": {},
            "issues": ["Response is not a JSON object."],
            "unsupported_numbers": [],
        }

    # 1. Validate structured claims.
    for key in CLAIM_KEYS:

        expected = finding.get(key)
        actual = response.get(key)

        matches = (
            key in response
            and type(actual) is type(expected)
            and actual == expected
        )

        checks[key] = matches

        if not matches:
            issues.append(f"Mismatch in {key}.")

    # 2. Validate that a reason is present.
    reason = response.get("reason")

    checks["reason_present"] = (
        isinstance(reason, str)
        and bool(reason.strip())
    )

    if not checks["reason_present"]:
        issues.append("Explanation reason is missing.")

    # 3. Verify numerical evidence.
    known = evidence_numbers(finding)

    generated = (
        extract_numbers(reason)
        if isinstance(reason, str)
        else set()
    )

    unsupported = sorted(generated - known)

    checks["numerical"] = not unsupported

    if unsupported:
        issues.append(
            "Unsupported numbers: "
            + ", ".join(unsupported)
        )

    return {
        "passed": all(checks.values()),
        "checks": checks,
        "issues": issues,
        "unsupported_numbers": unsupported,
    }
