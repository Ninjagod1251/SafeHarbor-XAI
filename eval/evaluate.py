"""Precision and recall per rule on the planted records.  Owner: data person.

    python eval/evaluate.py                  # planted xml vs answer_key.csv

A finding counts as correct when patient, field, value and rule all match
the answer key. A correct finding with the wrong allowed value (the fix) is
listed separately. Unknown fields sent to review are scored as rule "review".
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from safeharbor.ccda import find_xml, parse_ccda  # noqa: E402
from safeharbor.engine import check  # noqa: E402

PLANTED = ROOT / "data" / "planted"


def predicted(reports: list[dict]) -> dict[tuple, str]:
    out = {}
    for r in reports:
        for f in r["findings"]:
            out[(r["patient"], f["field"], str(f["value"]), f["rule"])] = str(f["allowed"])
        for f in r["review"]:
            out[(r["patient"], f["field"], str(f["value"]), "review")] = ""
    return out


def expected(answer_key: Path) -> dict[tuple, str]:
    with open(answer_key, encoding="utf-8") as fh:
        return {(row["patient"], row["field"], row["value"], row["rule"]): row["allowed"]
                for row in csv.DictReader(fh)}


def score(pred: dict, exp: dict) -> dict:
    rules = sorted({k[3] for k in pred} | {k[3] for k in exp})
    table, errors = [], []
    for rule in rules:
        p = {k for k in pred if k[3] == rule}
        e = {k for k in exp if k[3] == rule}
        tp, fp, fn = p & e, p - e, e - p
        prec = len(tp) / len(p) if p else 1.0
        rec = len(tp) / len(e) if e else 1.0
        table.append((rule, len(e), len(p), len(tp), len(fp), len(fn), prec, rec))
        errors += [("false positive", k) for k in sorted(fp)]
        errors += [("missed", k) for k in sorted(fn)]
        errors += [(f"wrong fix: got {pred[k]!r}, expected {exp[k]!r}", k)
                   for k in sorted(tp) if pred[k] != exp[k]]
    return {"table": table, "errors": errors}


def main() -> int:
    reports = check([parse_ccda(f) for f in find_xml([str(PLANTED / "xml")])])
    result = score(predicted(reports), expected(PLANTED / "answer_key.csv"))
    print(f"{'rule':16} {'expected':>8} {'found':>6} {'TP':>4} {'FP':>4} {'FN':>4} "
          f"{'precision':>9} {'recall':>7}")
    for rule, e, p, tp, fp, fn, prec, rec in result["table"]:
        print(f"{rule:16} {e:8} {p:6} {tp:4} {fp:4} {fn:4} {prec:9.2f} {rec:7.2f}")
    for kind, key in result["errors"]:
        print(f"  {kind}: {key}")
    print("all correct" if not result["errors"] else f"{len(result['errors'])} problems")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
