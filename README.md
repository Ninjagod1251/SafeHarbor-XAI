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

## Who owns what

Each owner presents the part they built, so questions in Q&A go to the person
who can answer them.

| Owner | Files | Presents |
|---|---|---|
| **Data and evaluation**: Jiya or Spencer | `safeharbor/ccda.py`, `safeharbor/facts.py`, `data/`, `eval/` | Problem, evaluation |
| **Rules and trace**: Chris | `kb/*.pl`, `safeharbor/engine.py` | Representation and reasoning |
| **App and LLM**: Jiya or Spencer | `app/`, `safeharbor/llm.py` | Live demo |

`docs/CONTRACT.md` is the agreement between the three parts. Change it before
you change a format.

## What's done and what's next

**Presentation:** draft slides and speaker notes are in [`docs/presentation/`](docs/presentation/).

Everything runs end to end today. On the generated sample (1,101 Synthea
patients) the knowledge base finds 27,022 violations in under 3 seconds. On the 6
planted records it matches all 33 hand-written answers.

**Data and evaluation**
- [ ] Add planted records until every rule has two or more positives and one
  near-miss (`data/planted/make_planted.py`). Write the expected answers from
  the regulation, not from the checker's output.
- [ ] Parse the other dated sections (medications, procedures, immunizations,
  results). See the TODO in `safeharbor/ccda.py`.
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
