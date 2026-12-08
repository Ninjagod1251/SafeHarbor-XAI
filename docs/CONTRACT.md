# Contract between the three parts

These formats are how the parser, the knowledge base and the app talk to each
other. If you need to change one, change this file in the same commit and tell
the other two owners.

```
C-CDA XML ──parser──▶ field/3 facts ──Prolog KB──▶ JSON report ──Flask──▶ dashboard
 (data)                 (format 1)       (Chris)      (format 2)    (app)
                                                          │
                                       answer_key.csv ◀───┘ evaluation (format 3)
```

## 1. Facts: parser → knowledge base

One Prolog fact per field value, in a `.facts` file (not `.pl`: `swipl`
would load a `.pl` argument as a program):

```prolog
field(p_planted01, name,       'John Smith').
field(p_planted01, zip,        '92831').        % always a quoted atom: keeps leading zeros
field(p_planted01, birth_date, '1932-04-15').   % dates are 'YYYY-MM-DD', or 'YYYY'
field(p_planted01, age,        94).             % the only integer; computed by the parser
```

- **Patient id**: `p_` plus the first 12 letters/digits of the record id
  (`safeharbor/facts.py: patient_id`). Planted record `planted01` is `p_planted01`.
- **Age** is computed by the parser from the birth date, as of the record's own
  date (`ClinicalDocument/effectiveTime`).
- A field can appear many times (diagnoses, visit dates). Exact duplicates are dropped.
- The KB only accepts ground `field/3` terms, so a facts file can't run code.

### Field vocabulary

| Field | Meaning | Rule in `kb/hipaa.pl` |
|---|---|---|
| `name` | patient name | removed (A) |
| `street`, `city`, `county` | address below state level | removed (B) |
| `zip` | ZIP code | first 3 digits, or `000` for restricted areas (B) |
| `birth_date`, `encounter_date`, `death_date`, `medication_date`, `procedure_date`, `immunization_date`, `result_date` | dates tied to the patient | year only; birth date removed entirely at age 90+ (C) |
| `age` | age in years | `90+` when over 89 (C) |
| `phone`, `fax`, `email`, `url` | contact details | removed (D, E, F, N) |
| `ssn` | Social Security number | removed (G) |
| `mrn` | medical record number (first record id) | removed (H) |
| `other_id` | any other record id | removed (R) |
| `state`, `gender`, `race`, `ethnicity`, `language`, `diagnosis` | allowed as-is | passes |
| anything else, e.g. `telecom_sip` | unknown to the KB | **needs review** (closed world) |

## 2. Report: knowledge base → app

`swipl kb/cli.pl FILE.facts` (or `safeharbor.engine.check`) returns a JSON list,
one object per patient:

```json
{
  "patient": "p_planted01",
  "findings": [
    {
      "patient": "p_planted01",
      "field": "age",
      "value": 94,
      "rule": "hipaa_age_90",
      "allowed": "90+",
      "category": "C: dates and ages",
      "citation": "45 CFR 164.514(b)(2)(i)(C)",
      "rule_text": "Ages over 89, and any date element that would reveal such an age ...",
      "trace": [
        "Exit: (3) field(p_planted01, age, 94)",
        "Exit: (3) integer(94)",
        "Exit: (2) age(p_planted01, 94)",
        "Exit: (2) age_threshold(89)",
        "Exit: (2) 94>89",
        "Exit: (1) violation(p_planted01, age, 94, hipaa_age_90)",
        "Exit: (1) allowed(p_planted01, age, 94, '90+')",
        "Exit: (0) finding(p_planted01, age, 94, hipaa_age_90, '90+')"
      ]
    }
  ],
  "review": [{"field": "telecom_sip", "value": "pat@voip.example"}],
  "passed": [{"field": "diagnosis", "value": "Hypertension"}]
}
```

- `allowed` is the value Safe Harbor lets you keep: `"removed"`, a year, a
  3-digit ZIP, `"000"` or `"90+"`.
- One field can break two rules (a 94-year-old's birth date breaks both
  `hipaa_dates` and `hipaa_age_90`); each is its own finding.
- `trace` lists the successful proof, children before parents; the number is
  the depth. The app indents by it.
- `POST /api/explain` takes one finding object and returns:
  - `text`: human-readable explanation.
  - `provider`: LLM provider/model or template fallback.
  - `unsupported`: unsupported numbers in the displayed explanation.
  - `verification`: structured verification results.

### Explanation verification response

```json
{
  "text": "Human-readable explanation",
  "provider": "anthropic:claude-haiku-5-5",
  "unsupported": [],
  "verification": {
    "status": "passed",
    "passed": true,
    "checks": {
      "field": true,
      "value": true,
      "rule": true,
      "citation": true,
      "allowed": true,
      "reason_present": true,
      "numerical": true
    },
    "issues": [],
    "unsupported_numbers": []
  }
}
```

Verification statuses:

- `passed`: structured and numerical checks passed.
- `failed`: invalid or inconsistent LLM response; template used.
- `error`: generation or verification failed; template used. The issue
  names the exception type, e.g. `LLM generation or verification failed
  (AuthenticationError).`, but not its message; the server log has that.
- `not_run`: template mode selected without LLM verification.

Prolog remains responsible for compliance decisions and corrections.
Automated verification does not guarantee semantic correctness of
free-text reasoning.

The original Prolog report format remains unchanged.


## 3. Answer key: planted records → evaluation

`data/planted/answer_key.csv`, written by hand from the regulation:

```
patient,field,value,rule,allowed,note
p_planted01,age,94,hipaa_age_90,90+,"The proposal's example: John Smith, 94"
p_planted05,telecom_sip,pat@voip.example,review,,"..."
```

A finding is correct when `patient, field, value, rule` match; a correct
finding with a different `allowed` is reported as a wrong fix. Fields sent to
review use rule `review`.
