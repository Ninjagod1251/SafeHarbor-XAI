# SafeHarbor-XAI

Explainable HIPAA Safe Harbor checking with Prolog. CPSC 583 Knowledge
Representation and Reasoning, Fall 2026. Chris Cao, Jiya Prashant Desai,
Spencer Blunt.

The checker reads a patient record, turns it into Prolog facts, and finds
every field that breaks a Safe Harbor rule (45 CFR 164.514(b)(2)). Each
finding comes with the value you are allowed to keep, the regulation it comes
from, and the Prolog proof that led to it. An LLM can turn that proof into a
plain-English explanation, but Prolog makes every decision.

```
C-CDA XML ──parser──▶ field/3 facts ──Prolog KB──▶ JSON report ──Flask──▶ React dashboard
 safeharbor/ccda.py                   kb/*.pl                  app/server.py  app/web/
                                                                    └─ safeharbor/llm.py explains one finding
```

## Quick start

You need SWI-Prolog 9+ and Python 3.10+. Node 20.19+ is only needed for the
dashboard, and Java 17+ only to regenerate the sample data.

```bash
brew install swi-prolog                 # Windows/Linux: swi-prolog.org/download
pip install -r requirements.txt

python -m pytest -q                     # rules, parser, planted records, explanations
python eval/evaluate.py                 # precision/recall per rule on planted records

swipl kb/cli.pl data/planted/planted.facts   # the KB alone, no Python: prints JSON
python -m safeharbor check data/planted/xml --summary

python app/server.py                    # API on :5001
cd app/web && npm install && npm run dev   # dashboard on :5173, talks to the API
```

## Run the demo in Docker

Nothing else to install on the laptop: Docker Desktop is enough. The image has
SWI-Prolog, Python and the built dashboard.

```bash
git clone https://github.com/Ninjagod1251/SafeHarbor-XAI.git && cd SafeHarbor-XAI
read -rs ANTHROPIC_API_KEY && export ANTHROPIC_API_KEY   # optional: paste the key; it isn't shown or saved
docker compose up --build               # the first build takes a few minutes
```

Open http://localhost:5001 and stop with Ctrl+C. The key is passed in when the
container starts; it is never written into the image or the repo. Without a
key, explanations use the template.

## Who owns what

Each owner presents the part they built, so questions in Q&A go to the person
who can answer them.

| Owner | Files | Presents |
|---|---|---|
| **Data and evaluation**: Spencer | `safeharbor/ccda.py`, `safeharbor/facts.py`, `data/`, `eval/` | Problem, evaluation |
| **Rules and trace**: Chris | `kb/*.pl`, `safeharbor/engine.py` | Representation and reasoning |
| **App and LLM**: Jiya or Spencer | `app/`, `safeharbor/llm.py` | Live demo |

`docs/CONTRACT.md` is the agreement between the three parts. Change it before
you change a format.

## What's done and what's next

Everything runs end to end today. On the generated sample (1,101 Synthea
patients) the knowledge base finds 53,036 violations in about 5 seconds. On the
19 planted records it matches all 84 hand-written answers.

**Data and evaluation**
- [x] Add planted records until every rule has two or more positives and one
  near-miss (`data/planted/make_planted.py`). Write the expected answers from
  the regulation, not from the checker's output.
- [x] Parse the other dated sections (medications, procedures, immunizations,
  results).
- [ ] Put the evaluation table on a slide.

**Rules and trace**
- [ ] Rules for identifiers the parser doesn't emit yet (health plan, account
  and license numbers), with a unit test each in `kb/tests.pl`.
- [ ] A birth year alone (`'1930'`, no full date) can still show someone is
  90+, but age isn't computed then. Decide on a rule.
- [ ] Pick one finding to walk through on the slides: fact, rule, trace, explanation.

**App and LLM**
- [ ] Get an API key (Anthropic or OpenAI) and set `LLM_PROVIDER` and `LLM_MODEL`.
  Without one, the app uses a fixed template.
- [ ] Run the faithfulness check: for 10 explanations, confirm nothing appears
  that isn't in the trace or rule text. `unsupported` already flags invented numbers.
- [ ] Record a 2–3 minute backup video of the demo.

## How to read this code (start here)

1. `docs/CONTRACT.md`: the three formats.
2. `kb/hipaa.pl`: the rules. Every Safe Harbor requirement is one fact or rule.
3. `kb/explain.pl`: how a proof becomes the "Exit:" trace (about 20 lines).
4. Try it in Prolog yourself:
   ```
   $ swipl kb/report.pl
   ?- load_facts_file('data/planted/planted.facts').
   ?- finding(p_planted01, Field, Value, Rule, Allowed).
   ?- prove(finding(p_planted01, age, 94, R, A), P), proof_lines(P, L).
   ```
5. `safeharbor/ccda.py`, then `app/server.py`, then `app/web/src/App.jsx`.

## Decisions in this starter (confirm as a team)

These refine the proposal. Each is easy to reverse.

1. **Traces come from a small meta-interpreter (`prove/2`), not the
   `prolog_trace_interception/4` hook.** The tracer also reports goals from
   branches that later fail, which then have to be filtered out. A
   meta-interpreter returns only the proof that succeeded, and the output uses
   the same `Exit:` lines.
2. **Python runs `swipl` as a subprocess instead of using pyswip.** There's
   nothing extra to install, it behaves the same on Mac and Windows, and web
   requests share no Prolog state. `safeharbor/engine.py` is the only place
   this happens, if you want to switch back.
3. **`violation/4` includes the value.** A patient has many visit dates, so
   `violation(Patient, Field, Rule)` alone can't tell them apart. The
   proposal's 3-argument form still works.
4. **No SQLite.** Reports are JSON.
5. **Age is computed as of the record's date**, so results never change with
   the day you run them.
6. **Restricted ZIPs** use the 17 three-digit prefixes HHS publishes, which
   are based on the 2000 Census.

## Data

`data/generate_sample.sh` regenerates the exact same 1,101 patients on any
machine: Synthea v4.0.0, fixed seeds and a fixed date. That way nobody has to
share the 21 GB download. It writes 900 California patients and 100 Wyoming
patients, plus the ones who died during the simulation. Wyoming is included
because several of its ZIP areas are restricted, so the `000` rule fires on
generated data too. `data/sample.facts` is those patients already parsed,
so you can run the KB without Java. All data here is synthetic.

## Limits

This is an educational prototype on synthetic data, not a certified
compliance tool. Out of scope: free-text notes, identifiers of relatives or
employers, and Safe Harbor's "no actual knowledge" condition.

## Enhanced Explainability and Faithfulness Verification

The explanation pipeline uses a neuro-symbolic architecture:

1. Prolog detects violations and generates recommended corrections.
2. The reasoning engine supplies regulatory text and proof traces.
3. The LLM generates a structured JSON explanation.
4. A deterministic verifier compares structured claims with Prolog findings.
5. Invalid responses are rejected and replaced with template explanations.
6. The React dashboard displays explanations, proof traces and verification results.

### Automated Verification

Seven checks are implemented:

- Field consistency
- Original value consistency
- Rule consistency
- Regulatory citation consistency
- Recommended correction consistency
- Explanation presence
- Numerical consistency

The enhanced numerical checker preserves leading zeros and excludes
internal trace depth and patient identifiers from numerical evidence.

### Dashboard Enhancements

- Dataset-wide analysis statistics
- Patient-level findings and review summaries
- Original and recommended value comparison
- Separate explanation, Prolog proof and verification tabs
- LLM provider identification
- Verification failure reporting
- Loading and network-error handling
- Synthetic-data-only disclaimer

### Explanation Evaluation

Run the controlled faithfulness benchmark:

```bash
python eval/evaluate_faithfulness.py
```

Results from 13 manually constructed candidate responses:

| Metric | Original | Enhanced |
|---|---:|---:|
| Precision | 100.00% | 100.00% |
| Recall | 9.09% | 81.82% |
| Accuracy | 23.08% | 84.62% |
| F1-score | 16.67% | 90.00% |

The enhanced checker detected 9 of 11 deliberately incorrect responses,
compared with 1 of 11 for the original numerical checker.

With Flask running and an LLM provider configured, run:

```bash
python eval/evaluate_live_explanations.py
```

Live evaluation using Claude Haiku 5.5 across 10 distinct rules:

- Automated verification passed: 10/10
- Individual checks passed: 70/70
- Template fallbacks: 0
- Correct recommended corrections: 10/10

### Limitations

The controlled benchmark uses a small, manually constructed dataset
and does not establish real-world hallucination detection rates.

Structural and numerical checks cannot guarantee semantic correctness.
Incorrect relationships between supported numbers and unsupported
non-numerical claims may remain undetected. Explanations can also
omit important reasoning while passing automated checks.

The explanation endpoint assumes that supplied findings originate from
the reasoning engine; their provenance is not independently verified.

This system is an educational prototype for synthetic data only.
It is not a certified HIPAA compliance or de-identification tool.
