"""Build the sitrep: fetch GDACS, filter, write dashboard.html at the repo root.

On any FeedError the existing dashboard is left untouched and the exit code
is non-zero — a broken feed must never produce a broken sitrep.
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from sitrep.gdacs import FeedError, fetch_events, parse_events
from sitrep.model import Severity
from sitrep.render import render_sitrep

DASHBOARD = Path(__file__).resolve().parent.parent / "dashboard.html"


def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="sitrep: %(message)s")
    try:
        raw = fetch_events()
        events = parse_events(raw)
    except FeedError as exc:
        print(f"sitrep: {exc} — dashboard left untouched", file=sys.stderr)
        return 1

    html = render_sitrep(events, generated_at=datetime.now(timezone.utc))
    DASHBOARD.write_text(html, encoding="utf-8")
    shown = sum(1 for e in events if e.severity in (Severity.CRITICAL, Severity.HIGH))
    print(f"sitrep: {shown} event(s) shown, {len(events)} tracked -> {DASHBOARD.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
