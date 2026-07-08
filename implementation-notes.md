# Implementation notes

Kept by the agent, reviewed by you. One entry per working block.

## Decisions

### 2026-07-08 — Slice 2 (USGS + dedup)

- USGS feed: `4.5_week.geojson` only. M4.5 is the USGS global-completeness
  threshold (prd.html §3); sub-4.5 quakes are dropped at ingest. The week
  window gives lookback matching GDACS's multi-day current picture.
- `Incident` introduced (in-memory only — persistence is Slice 3): a group of
  per-feed `NormalizedEvent` observations describing one disaster. Display
  prefers the GDACS observation; magnitude prefers the USGS instrument reading.
- Dedup is spatiotemporal (hazard EQ + time ±10 min + epicentres ≤100 km +
  magnitude ±0.5 when both known): EVENTS4APP's `sourceid` field is empty in
  practice, so no upstream-ID join exists. GDACS magnitude comes from
  `severitydata.severity` (EQ only — for other hazards that field is wind
  speed/discharge). Matching is one-to-one, assigned globally by smallest time
  gap. Live run 2026-07-08: 19 of ~19 GDACS EQ events merged with USGS.
- USGS severity: PAGER red/orange → Critical, yellow → High, **M≥6 with PAGER
  still null → Watch** (PAGER lags ~30 min; a big quake with no verdict is not
  assumed green), PAGER green → Tracked even at M6+ (the impact verdict beats
  magnitude). The Watch tier is now live in the sitrep.
- Failure policy unchanged from Slice 1: either feed failing aborts the run
  (exit non-zero, dashboard untouched). Per-feed degradation is Slice 5.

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
