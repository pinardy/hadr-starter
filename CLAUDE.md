# CLAUDE.md

## Language & tooling

Python 3.12 managed with uv. Runtime dependency: requests. Dev dependency: pytest.
Setup: `uv sync`. Run the pipeline: `uv run python -m sitrep`.

## Test command

    uv run pytest

## Conventions

- The product spec is `prd.html`; build it slice by slice in the order it defines.
- `NormalizedEvent` and `Incident` (sitrep/model.py) are the only shapes that
  cross module boundaries — feed-specific fields stay inside the feed client.
  `NormalizedEvent` is one feed's observation; `Incident` is the deduplicated
  group describing one real-world disaster.
- Feeds are parsed defensively: an unusable response raises `FeedError` and the
  run exits non-zero leaving `dashboard.html` untouched; a single broken feature
  is skipped with a warning. Never render a sitrep from a half-parsed feed.
- Severity derives from GDACS event-level `alertlevel`, never `episodealertlevel`.
- UTC internally; Asia/Singapore only for display stamps.
- `dashboard.html` is the committed product; `reports/` and `*.sitrep.html` are
  never committed (see .gitignore).
- Tests run offline against fixtures in `tests/fixtures/`; only `python -m sitrep`
  touches the network.

## Deviations policy

Any departure from `prd.html` or this file is recorded in
`implementation-notes.md` under Deviations, with the reason, before merging.
An undocumented deviation is a bug.
