# Notes for AI coding assistants

- `docs/CONTRACT.md` defines the formats between parser, KB and app. Keep code and contract in sync.
- Run `python -m pytest -q` and `python eval/evaluate.py` before committing.
- `kb/hipaa.pl` must stay cut-free (no `!`): `kb/explain.pl` does not model cuts.
- Every rule change needs a test in `kb/tests.pl`. Expected answers in `data/planted/make_planted.py` are written from the regulation, never copied from checker output.
- Never commit `data/raw/` or real patient data. All data is synthetic (Synthea).
