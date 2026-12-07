"""End-to-end tests.  Run:  python -m pytest -q"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

from evaluate import PLANTED, expected, predicted, score  # noqa: E402
from safeharbor.ccda import find_xml, parse_ccda  # noqa: E402
from safeharbor.engine import check, swipl_path  # noqa: E402
from safeharbor.facts import Record  # noqa: E402
from safeharbor.llm import explain, unsupported  # noqa: E402


def test_prolog_unit_tests():
    proc = subprocess.run([swipl_path(), "-g", "run_tests", "-t", "halt",
                           str(ROOT / "kb" / "tests.pl")], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_planted_records_match_answer_key():
    reports = check([parse_ccda(f) for f in find_xml([str(PLANTED / "xml")])])
    result = score(predicted(reports), expected(PLANTED / "answer_key.csv"))
    assert result["errors"] == []


def test_parser_reads_synthea_record():
    rec = parse_ccda(ROOT / "tests" / "fixtures" / "synthea_sample.xml")
    fields = {name for name, _ in rec.fields}
    assert {"mrn", "name", "street", "city", "zip", "birth_date", "age", "gender"} <= fields
    assert dict(rec.fields)["zip"] == "95354"


def test_parser_reads_other_dated_sections():
    rec = parse_ccda(ROOT / "tests" / "fixtures" / "synthea_sample.xml")
    fields = {name for name, _ in rec.fields}
    assert {"procedure_date", "immunization_date"} <= fields
    report = check([rec])[0]
    assert report["review"] == []          # the KB knows every field the parser emits
    dated = {f["field"] for f in report["findings"] if f["rule"] == "hipaa_dates"}
    assert {"procedure_date", "immunization_date"} <= dated


def test_quotes_survive_the_round_trip():
    rec = Record("p_test", [("name", "Siobhan O'Brien"), ("street", "1 Back\\slash Rd")])
    findings = check([rec])[0]["findings"]
    assert {f["value"] for f in findings} == {"Siobhan O'Brien", "1 Back\\slash Rd"}


def test_template_explanation_is_grounded():
    finding = check([Record("p_t", [("age", 94)])])[0]["findings"][0]
    result = explain(finding, provider="template")
    assert "94" in result["text"] and "90+" in result["text"]
    assert result["unsupported"] == []
    assert unsupported("The patient is 97 years old.", finding) == ["97"]
