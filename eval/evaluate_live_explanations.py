"""Evaluate live explanations using synthetic demo findings."""

import json
from pathlib import Path
from urllib.request import Request, urlopen


BASE_URL = "http://127.0.0.1:5001"


def request_json(endpoint, payload=None):
    body = None if payload is None else json.dumps(payload).encode()

    request = Request(
        BASE_URL + endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
    )

    with urlopen(request, timeout=120) as response:
        return json.loads(response.read())


# Select one finding from each distinct HIPAA rule.
patients = request_json("/api/demo")["patients"]

selected = {}

for patient in patients:
    for finding in patient["findings"]:
        selected.setdefault(finding["rule"], finding)

findings = list(selected.values())[:10]

assert len(findings) == 10, "Expected 10 distinct rule categories"

results = []

print("SAFEHARBOR-XAI: LIVE LLM EVALUATION")
print("=" * 65)

for i, finding in enumerate(findings, start=1):

    print(f"\nCASE {i} OF {len(findings)}")
    print("-" * 65)

    print("Patient:", finding["patient"])
    print("Field:", finding["field"])
    print("Original value:", finding["value"])
    print("Rule:", finding["rule"])
    print("Regulatory text:", finding["rule_text"])
    print("Expected correction:", finding["allowed"])

    result = request_json("/api/explain", finding)

    verification = result.get("verification", {})

    print("\nExplanation:", result["text"])
    print("Provider:", result["provider"])
    print("Verification:", verification.get("status"))

    checks = verification.get("checks", {})

    print(
        "Checks passed:",
        sum(value is True for value in checks.values()),
        "/",
        len(checks),
    )

    results.append({
        "finding": finding,
        "explanation": result,
        "manual_review": None,
    })

    # Save progress after every completed request.
    Path("/tmp/safeharbor-live-evaluation.json").write_text(
        json.dumps(results, indent=2)
    )

    if i == 1 and verification.get("status") in ("error", "not_run"):
        print("\nLLM unavailable or disabled. Stopping evaluation.")
        break


accepted = sum(
    item["explanation"].get("verification", {}).get("status")
    == "passed"
    for item in results
)

fallback = sum(
    item["explanation"]["provider"].startswith("template")
    for item in results
)

print("\n" + "=" * 65)
print("LIVE EVALUATION SUMMARY")
print("=" * 65)

print("Cases evaluated:", len(results))
print("LLM responses passing automated checks:", accepted)
print("Template fallbacks:", fallback)

if results:
    print(
        "Automated acceptance rate:",
        f"{accepted / len(results):.2%}"
    )

print("\nManual semantic review is still required.")
print("Results saved to /tmp/safeharbor-live-evaluation.json")
