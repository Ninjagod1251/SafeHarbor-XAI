"""Planted test records + answer key.  Owner: Spencer

Each record below is a small C-CDA file with violations we put there on
purpose. `expected` is written by hand from the regulation -- NOT copied from
the checker's output -- so the evaluation actually tests the rules.

    python data/planted/make_planted.py      # writes xml/ and answer_key.csv

Add records until every rule has at least two positives and one near-miss
(like planted03, age 89, which must NOT be flagged).
"""
import csv
import sys
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from safeharbor.facts import patient_id  # noqa: E402  same ids as the parser

H = "urn:hl7-org:v3"
SSN_OID = "2.16.840.1.113883.4.1"
MRN_OID = "2.16.840.1.113883.19.5"
OTHER_OID = "2.16.840.1.113883.19.6"

PLANTED = [
    dict(id="planted01", note="The proposal's example: John Smith, 94",
         doc="2026-11-01", name="John Smith", birth="1932-04-15", gender="M",
         state="California", zip="92831", telecom=["tel:714-555-0123"],
         diagnoses=["Hypertension"],
         expected=[("mrn", "planted01", "hipaa_mrn", "removed"),
                   ("name", "John Smith", "hipaa_names", "removed"),
                   ("phone", "714-555-0123", "hipaa_phone", "removed"),
                   ("zip", "92831", "hipaa_zip3", "928"),
                   ("birth_date", "1932-04-15", "hipaa_dates", "removed"),
                   ("birth_date", "1932-04-15", "hipaa_age_90", "removed"),
                   ("age", "94", "hipaa_age_90", "90+")]),

    dict(id="planted02", note="Restricted ZIP (036), street, city, email, visit dates",
         doc="2026-11-01", name="Jane Doe", birth="1980-06-30", gender="F",
         street="9 Elm St", city="Claremont", state="New Hampshire", zip="03601",
         telecom=["mailto:jane.doe@example.com"], diagnoses=["Asthma"],
         encounters=["2026-03-02", "2026-09-15"],
         expected=[("mrn", "planted02", "hipaa_mrn", "removed"),
                   ("name", "Jane Doe", "hipaa_names", "removed"),
                   ("street", "9 Elm St", "hipaa_geo", "removed"),
                   ("city", "Claremont", "hipaa_geo", "removed"),
                   ("zip", "03601", "hipaa_zip3", "000"),
                   ("email", "jane.doe@example.com", "hipaa_email", "removed"),
                   ("birth_date", "1980-06-30", "hipaa_dates", "1980"),
                   ("encounter_date", "2026-03-02", "hipaa_dates", "2026"),
                   ("encounter_date", "2026-09-15", "hipaa_dates", "2026")]),

    dict(id="planted03", note="Near-miss: age 89 must NOT get the 90+ rule",
         doc="2026-11-01", name="Alex Rivera", birth="1937-01-10", gender="M",
         state="California", zip="92612",
         expected=[("mrn", "planted03", "hipaa_mrn", "removed"),
                   ("name", "Alex Rivera", "hipaa_names", "removed"),
                   ("zip", "92612", "hipaa_zip3", "926"),
                   ("birth_date", "1937-01-10", "hipaa_dates", "1937")]),

    dict(id="planted04", note="Boundary: turned 90 the day before the record",
         doc="2026-11-01", name="Maria Chen", birth="1936-10-31", gender="F",
         state="California", zip="90210",
         expected=[("mrn", "planted04", "hipaa_mrn", "removed"),
                   ("name", "Maria Chen", "hipaa_names", "removed"),
                   ("zip", "90210", "hipaa_zip3", "902"),
                   ("birth_date", "1936-10-31", "hipaa_dates", "removed"),
                   ("birth_date", "1936-10-31", "hipaa_age_90", "removed"),
                   ("age", "90", "hipaa_age_90", "90+")]),

    dict(id="planted05", note="SSN, extra id, fax, URL, unknown telecom; 3-digit ZIP and birth year already OK",
         doc="2026-11-01", name="Pat Lee", birth="1990", gender="F",
         state="California", zip="928", ssn="999-12-3456", other_id="INS-778812",
         telecom=["fax:714-555-0199", "https://patlee.example.com", "sip:pat@voip.example"],
         expected=[("mrn", "planted05", "hipaa_mrn", "removed"),
                   ("ssn", "999-12-3456", "hipaa_ssn", "removed"),
                   ("other_id", "INS-778812", "hipaa_other_id", "removed"),
                   ("name", "Pat Lee", "hipaa_names", "removed"),
                   ("fax", "714-555-0199", "hipaa_fax", "removed"),
                   ("url", "https://patlee.example.com", "hipaa_url", "removed"),
                   ("telecom_sip", "pat@voip.example", "review", "")]),

    dict(id=None, file="planted06", note="Already de-identified: nothing to flag",
         doc="2026-11-01", birth="1975", gender="F", state="Texas", zip="000",
         diagnoses=["Type 2 diabetes"], encounters=["2025"],
         expected=[]),

    dict(id="planted07", note="birth year, phone and SSN",
         doc="2026-11-01", name="George Wilson", birth="1978-04-12",
         gender="M", state="California", zip="928", ssn="222-33-4444",
         telecom=["tel:714-555-0202"],
         expected=[
             ("mrn", "planted07", "hipaa_mrn", "removed"),
             ("name", "George Wilson", "hipaa_names", "removed"),
             ("birth_date", "1978-04-12", "hipaa_dates", "1978"),
             ("phone", "714-555-0202", "hipaa_phone", "removed"),
             ("ssn", "222-33-4444", "hipaa_ssn", "removed")]),

    dict(id="planted08", note="birthday year, email and URL",
         doc="2026-11-01", name="Rachel Adams", birth="1989-08-19",
         gender="F", state="Texas", zip="750",
         telecom=["mailto:rachel.adams@example.org", "https://rachel.adams.org"],
         expected=[
             ("mrn", "planted08", "hipaa_mrn", "removed"),
             ("name", "Rachel Adams", "hipaa_names", "removed"),
             ("birth_date", "1989-08-19", "hipaa_dates", "1989"),
             ("email", "rachel.adams@example.org", "hipaa_email", "removed"),
             ("url", "https://rachel.adams.org", "hipaa_url", "removed")]),

    dict(id="planted09", note="Second other id",
         doc="2026-11-01", name="Clark Kent", birth="1965", gender="M", state="Florida",
         zip="331", other_id="INS-556677",
         expected=[
             ("mrn", "planted09", "hipaa_mrn", "removed"),
             ("name", "Clark Kent", "hipaa_names", "removed"),
             ("other_id", "INS-556677", "hipaa_other_id", "removed")]),

    dict(id="planted10", note="mrn, name, and birth year",
         doc="2026-11-01", name="Angela Martin", birth="1991-03-22", gender="F",
         state="Nevada", zip="895",
         expected=[
             ("mrn", "planted10", "hipaa_mrn", "removed"),
             ("name", "Angela Martin", "hipaa_names", "removed"),
             ("birth_date", "1991-03-22", "hipaa_dates", "1991")]),

    dict(id="planted11", note="Second restricted ZIP prefix (102)",
         doc="2026-11-01", name="Edward Cullen", birth="1982-06-11", gender="M",
         state="New York", zip="10242",
         expected=[
             ("mrn", "planted11", "hipaa_mrn", "removed"),
             ("name", "Edward Cullen", "hipaa_names", "removed"),
             ("zip", "10242", "hipaa_zip3", "000"),
             ("birth_date", "1982-06-11", "hipaa_dates", "1982")]),

    dict(id="planted12", note="ZIP and birth year",
         doc="2026-11-01", name="Laura Croft", birth="1972-09-17", gender="F", 
         state="California", zip="92840",
         expected=[
             ("mrn", "planted12", "hipaa_mrn", "removed"),
             ("name", "Laura Croft", "hipaa_names", "removed"),
             ("zip", "92840", "hipaa_zip3", "928"),
             ("birth_date", "1972-09-17", "hipaa_dates", "1972")]),

    dict(id="planted13", note="age 90+",
         doc="2026-11-01", name="Targaret Mhatcher", birth="1925-10-13",
         gender="F", state="California", zip="902",
         expected=[
             ("mrn", "planted13", "hipaa_mrn", "removed"),
             ("name", "Targaret Mhatcher", "hipaa_names", "removed"),
             ("birth_date", "1925-10-13", "hipaa_dates", "removed"),
             ("birth_date", "1925-10-13", "hipaa_age_90", "removed"),
             ("age", "101", "hipaa_age_90", "90+")]),

    dict(id="planted14", note="street, city, and ZIP",
         doc="2026-11-01", name="Peter Anderson", birth="1987", gender="M",
         street="77 Maple Road", city="Columbus", state="Ohio", zip="43004",
         expected=[
             ("mrn", "planted14", "hipaa_mrn", "removed"),
             ("name", "Peter Anderson", "hipaa_names", "removed"),
             ("street", "77 Maple Road", "hipaa_geo", "removed"),
             ("city", "Columbus", "hipaa_geo", "removed"),
             ("zip", "43004", "hipaa_zip3", "430")]),

    dict(id="planted15", note="birth year and encounter dates",
         doc="2026-11-01", name="Natalie Moore", birth="1994-10-05", gender="F",
         state="Arizona", zip="850", encounters=["2025-02-11", "2025-02-18"],
         expected=[
             ("mrn", "planted15", "hipaa_mrn", "removed"),
             ("name", "Natalie Moore", "hipaa_names", "removed"),
             ("birth_date", "1994-10-05", "hipaa_dates", "1994"),
             ("encounter_date", "2025-02-11", "hipaa_dates", "2025"),
             ("encounter_date", "2025-02-18", "hipaa_dates", "2025")]),

    dict(id="planted16", note="birth year and fax",
         doc="2026-11-01", name="Christopher Hall", birth="1988-01-30", gender="M",
         state="California", zip="928", telecom=["fax:714-555-0303"],
         expected=[
             ("mrn", "planted16", "hipaa_mrn", "removed"),
             ("name", "Christopher Hall", "hipaa_names", "removed"),
             ("birth_date", "1988-01-30", "hipaa_dates", "1988"),
             ("fax", "714-555-0303", "hipaa_fax", "removed")]),

    dict(id="planted17", note="Near-miss: ordinary telephone is not a fax number",
         doc="2026-11-01", name="Victor Nelson", birth="1984", gender="M",
         state="Oregon", zip="972", telecom=["tel:503-555-0404"],
         expected=[
             ("mrn", "planted17", "hipaa_mrn", "removed"),
             ("name", "Victor Nelson", "hipaa_names", "removed"),
             ("phone", "503-555-0404", "hipaa_phone", "removed")]),

    dict(id="planted18", note="Near-miss: ordinary identifier is not an SSN",
         doc="2026-11-01", name="Hannah Brooks", birth="1993",
         gender="F", state="Utah", zip="840",
         other_id="PATIENT-48291",
         expected=[
             ("mrn", "planted18", "hipaa_mrn", "removed"),
             ("name", "Hannah Brooks", "hipaa_names", "removed"),
             ("other_id", "PATIENT-48291", "hipaa_other_id", "removed")]),

    dict(id="planted19", note="Near-miss: ordinary clinical code is not a other id",
         doc="2026-11-01", name="Samuel Foster", birth="1979", gender="M", state="Maine",
         zip="041", diagnoses=["DX-CLINICAL-7392"],
         expected=[
             ("mrn", "planted19", "hipaa_mrn", "removed"),
             ("name", "Samuel Foster", "hipaa_names", "removed")])

]


def hl7(d: str) -> str:
    return d.replace("-", "")


def sub(parent, tag, text=None, **attrs):
    el = etree.SubElement(parent, f"{{{H}}}{tag}", {k: v for k, v in attrs.items() if v})
    if text is not None:
        el.text = text
    return el


def build(r: dict) -> bytes:
    doc = etree.Element(f"{{{H}}}ClinicalDocument", nsmap={None: H})
    sub(doc, "effectiveTime", value=hl7(r["doc"]))
    role = sub(sub(doc, "recordTarget"), "patientRole")
    if r.get("id"):
        sub(role, "id", root=MRN_OID, extension=r["id"])
    else:
        sub(role, "id", nullFlavor="NI")
    if r.get("ssn"):
        sub(role, "id", root=SSN_OID, extension=r["ssn"])
    if r.get("other_id"):
        sub(role, "id", root=OTHER_OID, extension=r["other_id"])
    addr = sub(role, "addr", use="HP")
    for tag, key in (("streetAddressLine", "street"), ("city", "city"),
                     ("state", "state"), ("postalCode", "zip")):
        if r.get(key):
            sub(addr, tag, r[key])
    for value in r.get("telecom", []):
        sub(role, "telecom", value=value)
    pat = sub(role, "patient")
    if r.get("name"):
        given, family = r["name"].rsplit(" ", 1)
        name = sub(pat, "name")
        sub(name, "given", given)
        sub(name, "family", family)
    sub(pat, "administrativeGenderCode", code=r["gender"])
    sub(pat, "birthTime", value=hl7(r["birth"]))

    body = sub(sub(doc, "component"), "structuredBody")
    problems = sub(sub(body, "component"), "section")
    sub(problems, "code", code="11450-4")
    sub(problems, "title", "Problems")
    for dx in r.get("diagnoses", []):
        obs = sub(sub(sub(problems, "entry"), "act"), "entryRelationship")
        sub(sub(obs, "observation"), "value", displayName=dx)
    encounters = sub(sub(body, "component"), "section")
    sub(encounters, "code", code="46240-8")
    sub(encounters, "title", "Encounters")
    for day in r.get("encounters", []):
        enc = sub(sub(encounters, "entry"), "encounter")
        sub(sub(enc, "effectiveTime"), "low", value=hl7(day))
    return etree.tostring(doc, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def main() -> None:
    out = HERE / "xml"
    out.mkdir(exist_ok=True)
    rows = []
    for r in PLANTED:
        stem = r.get("file") or r["id"]
        (out / f"{stem}.xml").write_bytes(build(r))
        patient = patient_id(r.get("id") or stem)
        rows += [dict(patient=patient, field=f, value=v, rule=rule, allowed=a, note=r["note"])
                 for f, v, rule, a in r["expected"]]
    with open(HERE / "answer_key.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["patient", "field", "value", "rule", "allowed", "note"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(PLANTED)} records and {len(rows)} expected findings")


if __name__ == "__main__":
    main()
