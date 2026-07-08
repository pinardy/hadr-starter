# Implementation notes

Kept by the agent, reviewed by you. One entry per working block.

## Decisions

### 2026-07-08 — Slice 1 (GDACS → sitrep)

- Stack: Python 3.12 + uv, requests + pytest (user decision; recorded in CLAUDE.md).
- Severity uses GDACS **event-level** `alertlevel` (Red→Critical, Orange→High,
  Green→Tracked). `episodealertlevel` is ignored for reporting per prd.html §2;
  Watch tier stays unused until escalation/USGS signals exist (Slices 2–3).
- Sitrep shows Critical+High only; Green events appear as a tracked count in the
  footer for transparency.
- Fetch/parse failure policy: any unusable feed response (including the known
  GDACS NULL-byte glitch payloads) raises `FeedError`; the run exits non-zero and
  the previous `dashboard.html` is left untouched. Last-good caching is Slice 5.
- Tests are offline: a real EVENTS4APP payload captured 2026-07-08 lives in
  `tests/fixtures/gdacs_events.json` (100 features: 1 Red, 2 Orange, 97 Green).

## Open questions

- EVENTS4APP returned exactly 100 features — likely the same 100-record page cap
  as the search endpoint. Does it silently truncate the current picture, and do
  we need `geteventlist/SEARCH` with pagination instead? Investigate in Slice 3
  (memory/diffing) where completeness starts to matter.
- Whether the EVENTS4APP window gives enough lookback for a once-daily run, or
  Slice 3 needs the dated SEARCH endpoint.

## Deviations

<!-- Anything built that departs from the PRD or CLAUDE.md is recorded here,
     with the reason. An undocumented deviation is a bug. -->

- None for Slice 1.
