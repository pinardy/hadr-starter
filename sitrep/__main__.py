"""Build the sitrep: fetch GDACS + USGS, resolve into incidents, write
dashboard.html at the repo root.

On any FeedError the existing dashboard is left untouched and the exit code
is non-zero — a broken feed must never produce a broken sitrep. Per-feed
degradation (render what we have, note what's missing) is Slice 5.
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from sitrep import gdacs, usgs
from sitrep.geojson import FeedError
from sitrep.render import SHOWN, render_sitrep
from sitrep.resolve import resolve

DASHBOARD = Path(__file__).resolve().parent.parent / "dashboard.html"


def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="sitrep: %(message)s")
    try:
        gdacs_events = gdacs.parse_events(gdacs.fetch_events())
        usgs_quakes = usgs.parse_quakes(usgs.fetch_quakes())
    except FeedError as exc:
        print(f"sitrep: {exc} — dashboard left untouched", file=sys.stderr)
        return 1

    incidents = resolve(gdacs_events, usgs_quakes)
    html = render_sitrep(incidents, generated_at=datetime.now(timezone.utc))
    DASHBOARD.write_text(html, encoding="utf-8")

    shown = sum(1 for i in incidents if i.severity in SHOWN)
    merged = sum(1 for i in incidents if len(i.feeds) > 1)
    print(
        f"sitrep: {shown} incident(s) shown, {len(incidents)} total "
        f"({len(gdacs_events)} GDACS + {len(usgs_quakes)} USGS observations, "
        f"{merged} merged) -> {DASHBOARD.name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
