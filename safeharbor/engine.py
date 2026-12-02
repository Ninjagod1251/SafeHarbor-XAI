"""Python -> Prolog bridge.  Owner: Chris.

Runs kb/cli.pl in a separate `swipl` process: facts go in on stdin, the
JSON report described in docs/CONTRACT.md comes back on stdout. A fresh
process per call means no shared Prolog state between web requests, and
nothing to install beyond SWI-Prolog itself.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .facts import Record, to_prolog

KB_CLI = Path(__file__).resolve().parent.parent / "kb" / "cli.pl"
MAC_APP = "/Applications/SWI-Prolog.app/Contents/MacOS/swipl"


class KBError(RuntimeError):
    pass


def swipl_path() -> str:
    found = os.environ.get("SWIPL") or shutil.which("swipl")
    if not found and Path(MAC_APP).exists():
        found = MAC_APP
    if not found:
        raise KBError("SWI-Prolog not found: install it (brew install swi-prolog) "
                      "or set SWIPL=/path/to/swipl")
    return found


def run_kb(facts: str, timeout: int = 600) -> list[dict]:
    """Check Prolog facts text; return one report dict per patient."""
    proc = subprocess.run([swipl_path(), str(KB_CLI), "-"], input=facts,
                          capture_output=True, text=True, encoding="utf-8",
                          timeout=timeout)
    if proc.returncode != 0:
        raise KBError(proc.stderr.strip() or f"swipl exited {proc.returncode}")
    return json.loads(proc.stdout)


def check(records: list[Record]) -> list[dict]:
    return run_kb(to_prolog(records)) if records else []
