"""C-CDA XML (Synthea's export) -> Record.  Owner: Spencer

C-CDA is HL7's clinical document format. The parts we read:

    ClinicalDocument/effectiveTime            when the record was written;
                                              used as "today" for the age
    recordTarget/patientRole
        id            record numbers (the SSN has its own OID, see SSN_OID)
        addr          street, city, county, state, ZIP
        telecom       tel: / fax: / mailto: / http: values
        patient/name, birthTime, administrativeGenderCode, raceCode,
                      ethnicGroupCode, languageCommunication
    section 11450-4  (Problems)    diagnosis names
    section 46240-8  (Encounters)  visit dates
    sections 10160-0 (Medications), 47519-4 (Procedures),
             11369-6 (Immunizations), 30954-2 (Results)
                                    every effectiveTime date in them
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from lxml import etree

from .facts import Record, age_on, patient_id

NS = {"h": "urn:hl7-org:v3", "sdtc": "urn:hl7-org:sdtc"}
SSN_OID = "2.16.840.1.113883.4.1"
PROBLEMS = "11450-4"
ENCOUNTERS = "46240-8"
MEDICATIONS = "10160-0"
PROCEDURES = "47519-4"
IMMUNIZATIONS = "11369-6"
RESULTS = "30954-2"
TELECOM_FIELDS = {"tel": "phone", "fax": "fax", "mailto": "email",
                  "http": "url", "https": "url"}
DATED_SECTIONS = {MEDICATIONS: "medication_date", PROCEDURES: "procedure_date",
    IMMUNIZATIONS: "immunization_date", RESULTS: "result_date"}



def hl7_date(ts: str | None) -> str | None:
    """'19891225061458' -> '1989-12-25'; '1989' -> '1989'."""
    if not ts or not ts[:4].isdigit():
        return None
    if len(ts) >= 8 and ts[:8].isdigit():
        return f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
    return ts[:4]


def as_date(iso: str | None) -> date | None:
    return date.fromisoformat(iso) if iso and len(iso) == 10 else None


def text(el) -> str:
    return " ".join("".join(el.itertext()).split()) if el is not None else ""

def extract_effective_dates(element) -> list[str]:
    """Extract dates from effectiveTime elements, including intervals."""
    dates = []
    for effective_time in element.iterfind(".//h:effectiveTime", NS):
        # Point-in-time date
        value = effective_time.get("value")
        if value:
            parsed = hl7_date(value)
            if parsed:
                dates.append(parsed)

        # Interval dates
        for boundary in ("low", "high", "center"):
            el = effective_time.find(f"h:{boundary}", NS)
            if el is not None:
                parsed = hl7_date(el.get("value"))
                if parsed:
                    dates.append(parsed)
    return dates

def parse_ccda(path: str | Path) -> Record:
    path = Path(path)
    root = etree.parse(str(path)).getroot()
    role = root.find(".//h:recordTarget/h:patientRole", NS)
    if role is None:
        raise ValueError(f"{path.name}: no recordTarget/patientRole")
    pat = role.find("h:patient", NS)

    # --- record numbers: the first non-SSN id is the medical record number
    ids = []
    for el in role.findall("h:id", NS):
        ext = el.get("extension")
        if ext:
            ids.append(("ssn" if el.get("root") == SSN_OID else "id", ext))
    record_ids = [v for kind, v in ids if kind == "id"]
    mrn = record_ids[0] if record_ids else None
    rec = Record(patient_id(mrn or path.stem), source=path.name)
    for kind, value in ids:
        if kind == "ssn":
            rec.add("ssn", value)
        elif value == mrn:
            rec.add("mrn", value)
        else:
            rec.add("other_id", value)

    # --- name(s)
    if pat is not None:
        for name in pat.findall("h:name", NS):
            rec.add("name", text(name))

    # --- address
    for addr in role.findall("h:addr", NS):
        for line in addr.findall("h:streetAddressLine", NS):
            rec.add("street", text(line))
        rec.add("city", text(addr.find("h:city", NS)))
        rec.add("county", text(addr.find("h:county", NS)))
        rec.add("state", text(addr.find("h:state", NS)))
        rec.add("zip", text(addr.find("h:postalCode", NS)))

    # --- phone, fax, email, web
    for tel in role.findall("h:telecom", NS):
        value = tel.get("value")
        if not value or ":" not in value:
            continue                       # nullFlavor = no value recorded
        scheme, rest = value.split(":", 1)
        scheme = scheme.lower()
        if scheme in ("http", "https"):
            rest = value                   # keep the whole URL
        rec.add(TELECOM_FIELDS.get(scheme, f"telecom_{scheme}"), rest.strip())

    # --- demographics
    birth = None
    if pat is not None:
        birth_el = pat.find("h:birthTime", NS)
        birth = hl7_date(birth_el.get("value")) if birth_el is not None else None
        rec.add("birth_date", birth)
        death_el = pat.find("sdtc:deceasedTime", NS)
        if death_el is not None:
            rec.add("death_date", hl7_date(death_el.get("value")))
        gender = pat.find("h:administrativeGenderCode", NS)
        rec.add("gender", gender.get("code") if gender is not None else None)
        race = pat.find("h:raceCode", NS)
        rec.add("race", race.get("displayName") if race is not None else None)
        eth = pat.find("h:ethnicGroupCode", NS)
        rec.add("ethnicity", eth.get("displayName") if eth is not None else None)
        lang = pat.find("h:languageCommunication/h:languageCode", NS)
        rec.add("language", lang.get("code") if lang is not None else None)

    # --- age on the record's date (the parser computes it, per the proposal)
    doc_time = root.find("h:effectiveTime", NS)
    record_day = as_date(hl7_date(doc_time.get("value"))) if doc_time is not None else None
    if as_date(birth) and record_day:
        rec.add("age", age_on(as_date(birth), record_day))

    # --- sections
    for section in root.iter("{urn:hl7-org:v3}section"):
        code_el = section.find("h:code", NS)
        code = code_el.get("code") if code_el is not None else None
        if code == PROBLEMS:
            for value in section.iterfind(".//h:observation/h:value", NS):
                rec.add("diagnosis", value.get("displayName"))
        elif code == ENCOUNTERS:
            for enc in section.iterfind(".//h:encounter", NS):
                low = enc.find("h:effectiveTime/h:low", NS)
                when = low if low is not None else enc.find("h:effectiveTime", NS)
                if when is not None:
                    rec.add("encounter_date", hl7_date(when.get("value")))
        elif code in DATED_SECTIONS:
            field = DATED_SECTIONS[code]
            for when in extract_effective_dates(section):
                rec.add(field, when)
    return rec


def find_xml(paths: list[str]) -> list[Path]:
    """Expand files and folders (recursively) into a sorted list of .xml files."""
    out: list[Path] = []
    for p in map(Path, paths):
        out.extend(sorted(p.rglob("*.xml")) if p.is_dir() else [p])
    return out


if __name__ == "__main__":   # quick look: python -m safeharbor.ccda file.xml
    for f in find_xml(sys.argv[1:]):
        r = parse_ccda(f)
        print(r.patient, r.source)
        for name, value in r.fields:
            print(f"  {name:15} {value}")
