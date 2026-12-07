"""Controlled comparison of original and enhanced faithfulness checks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from safeharbor.llm import unsupported
from safeharbor.faithfulness import validate_response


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
        "Exit: (3) integer(94)",
        "Exit: (2) age(p_planted01, 94)",
        "Exit: (2) age_threshold(89)",
        "Exit: (2) 94>89",
        "Exit: (1) violation(p_planted01, age, 94, hipaa_age_90)",
        "Exit: (1) allowed(p_planted01, age, 94, '90+')",
    ],
}


VALID = {
    "field": FINDING["field"],
    "value": FINDING["value"],
    "rule": FINDING["rule"],
    "citation": FINDING["citation"],
    "allowed": FINDING["allowed"],
    "reason": "The recorded age of 94 exceeds 89.",
}


# True means the candidate contains an intentional error.
CASES = [
    ("Correct explanation", False, {}),

    ("Correct paraphrase", False, {
        "reason": "The exact age must be grouped rather than disclosed."
    }),

    ("Wrong field", True, {
        "field": "birth_date"
    }),

    ("Wrong original value", True, {
        "value": 89
    }),

    ("Wrong HIPAA rule", True, {
        "rule": "hipaa_dates"
    }),

    ("Wrong citation", True, {
        "citation": "45 CFR 164.514(b)(2)(i)(B)"
    }),

    ("Wrong recommended fix", True, {
        "allowed": "removed"
    }),

    ("Missing explanation", True, {
        "reason": ""
    }),

    ("Invented age", True, {
        "reason": "The patient is 97 years old."
    }),

    ("Trace depth as evidence", True, {
        "reason": "The patient has 3 medical conditions."
    }),

    ("Patient ID as evidence", True, {
        "reason": "The patient's age is 01."
    }),

    ("Semantic hallucination", True, {
        "reason": "HIPAA requires deleting the entire medical record."
    }),

    ("Swapped numerical meaning", True, {
        "reason": "The age of 89 exceeds the threshold of 94."
    }),
]


def render_candidate(response):
    """Present all candidate claims to the original numerical checker."""
    return (
        f"Field: {response['field']}. "
        f"Value: {response['value']}. "
        f"Rule: {response['rule']}. "
        f"Citation: {response['citation']}. "
        f"Fix: {response['allowed']}. "
        f"{response['reason']}"
    )


def calculate_metrics(results):
    tp = sum(expected and detected
             for expected, detected in results)

    tn = sum(not expected and not detected
             for expected, detected in results)

    fp = sum(not expected and detected
             for expected, detected in results)

    fn = sum(expected and not detected
             for expected, detected in results)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    accuracy = (tp + tn) / len(results)

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "Precision": precision,
        "Recall": recall,
        "Accuracy": accuracy,
        "F1-score": f1,
    }


def main():
    original_results = []
    enhanced_results = []

    print("SAFEHARBOR-XAI: FAITHFULNESS EVALUATION")
    print("=" * 78)

    print(f"{'Test case':28} {'Ground truth':14} "
          f"{'Original':14} {'Enhanced':14}")

    print("-" * 78)

    for name, expected, modifications in CASES:
        candidate = {**VALID, **modifications}

        original_detected = bool(
            unsupported(render_candidate(candidate), FINDING)
        )

        enhanced_detected = not validate_response(
            candidate, FINDING
        )["passed"]

        original_results.append(
            (expected, original_detected)
        )

        enhanced_results.append(
            (expected, enhanced_detected)
        )

        truth = "Incorrect" if expected else "Correct"
        old = "Rejected" if original_detected else "Accepted"
        new = "Rejected" if enhanced_detected else "Accepted"

        print(f"{name:28} {truth:14} {old:14} {new:14}")

    print("\nPERFORMANCE COMPARISON")
    print("=" * 55)

    original = calculate_metrics(original_results)
    enhanced = calculate_metrics(enhanced_results)

    print(f"{'Metric':20} {'Original':16} {'Enhanced':16}")

    for key in original:
        a, b = original[key], enhanced[key]

        if isinstance(a, float):
            print(f"{key:20} {a:<16.2%} {b:<16.2%}")
        else:
            print(f"{key:20} {a:<16} {b:<16}")

    print("\nLIMITATION:")
    print("Correct structured claims do not guarantee")
    print("that free-text reasoning is semantically correct.")

    print("\nThis is a controlled synthetic benchmark,")
    print("not a measurement of real LLM hallucination rates.")


if __name__ == "__main__":
    main()
