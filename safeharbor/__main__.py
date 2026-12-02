"""Command line.

  python -m safeharbor facts data/planted/xml -o data/planted/planted.facts
  python -m safeharbor check data/planted/xml -o reports/planted.json
  python -m safeharbor check data/raw --summary      # counts only

Paths can be .xml files or folders (searched recursively).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from .ccda import find_xml, parse_ccda
from .engine import check
from .facts import to_prolog


def load(paths: list[str]):
    records, failed = [], 0
    for f in find_xml(paths):
        try:
            records.append(parse_ccda(f))
        except Exception as e:  # a bad file should not stop a 1,000-file run
            failed += 1
            print(f"skipped {f.name}: {e}", file=sys.stderr)
    return records, failed


def summary(reports: list[dict], seconds: float) -> str:
    by_rule = Counter(f["rule"] for r in reports for f in r["findings"])
    review = sum(len(r["review"]) for r in reports)
    flagged = sum(1 for r in reports if r["findings"])
    lines = [f"{len(reports)} patients, {flagged} with findings, "
             f"{sum(by_rule.values())} findings, {review} fields for review, "
             f"{seconds:.1f}s"]
    lines += [f"  {rule:16} {n}" for rule, n in by_rule.most_common()]
    return "\n".join(lines)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="safeharbor")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("facts", "check"):
        p = sub.add_parser(name)
        p.add_argument("paths", nargs="+")
        p.add_argument("-o", "--out")
        if name == "check":
            p.add_argument("--summary", action="store_true")
    args = ap.parse_args(argv)

    records, failed = load(args.paths)
    if args.cmd == "facts":
        text = to_prolog(records)
    else:
        start = time.time()
        reports = check(records)
        if args.summary:
            print(summary(reports, time.time() - start))
        text = json.dumps(reports, indent=1)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out} ({len(records)} patients, {failed} skipped)")
    elif not (args.cmd == "check" and args.summary):
        print(text)


if __name__ == "__main__":
    main()
