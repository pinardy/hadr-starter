"""USGS earthquake feed client: fetch and parse the M4.5+ week window.

M4.5 is the USGS global-completeness threshold (prd.html §3) — below it only
US regional networks report densely, which would skew a global picture, so
smaller quakes are dropped at ingest. Severity comes from the PAGER impact
alert when present, never from magnitude alone: red/orange → Critical,
yellow → High, M≥6 with PAGER still pending → Watch, everything else Tracked.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import requests

from sitrep.geojson import FeedError, decode_payload
from sitrep.model import NormalizedEvent, Severity

FEED_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
MIN_MAGNITUDE = 4.5
WATCH_MAGNITUDE = 6.0

log = logging.getLogger(__name__)


def fetch_quakes(url: str = FEED_URL, timeout: int = 30) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise FeedError(f"USGS fetch failed: {exc}") from exc
    return decode_payload(response.content, feed="USGS")


def pager_severity(pager_alert: str | None, magnitude: float) -> Severity:
    if pager_alert in ("red", "orange"):
        return Severity.CRITICAL
    if pager_alert == "yellow":
        return Severity.HIGH
    if pager_alert is None and magnitude >= WATCH_MAGNITUDE:
        # PAGER takes ~30 min to appear; a big quake with no verdict yet is
        # worth watching, not worth assuming green.
        return Severity.WATCH
    return Severity.TRACKED


def parse_quakes(raw: dict) -> list[NormalizedEvent]:
    quakes = []
    for feature in raw["features"]:
        quake = _parse_feature(feature)
        if quake is not None:
            quakes.append(quake)
    return quakes


def _parse_feature(feature: object) -> NormalizedEvent | None:
    if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
        log.warning("skipping malformed USGS feature")
        return None
    props = feature["properties"]

    magnitude = props.get("mag")
    time_ms = props.get("time")
    if not isinstance(magnitude, (int, float)) or not isinstance(time_ms, (int, float)):
        log.warning("skipping USGS feature without mag/time: %s", feature.get("id"))
        return None
    if props.get("type") != "earthquake" or magnitude < MIN_MAGNITUDE:
        return None

    lat = lon = None
    geometry = feature.get("geometry")
    if isinstance(geometry, dict):
        coordinates = geometry.get("coordinates")
        if isinstance(coordinates, list) and len(coordinates) >= 2:
            lon, lat = coordinates[0], coordinates[1]

    pager_alert = props.get("alert") or None
    place = str(props.get("place") or "")
    # "61 km ENE of Olonkinbyen, Svalbard and Jan Mayen" -> region after comma
    country = place.rsplit(", ", 1)[-1] if ", " in place else ""
    source_ids = tuple(i for i in str(props.get("ids") or "").split(",") if i)

    return NormalizedEvent(
        hazard="EQ",
        name=str(props.get("title") or place or f"M {magnitude:g} earthquake"),
        country=country,
        iso3="",
        alert_level="",
        alert_score=0.0,
        severity=pager_severity(pager_alert, float(magnitude)),
        event_id=0,
        episode_id=0,
        glide="",
        from_date="",
        to_date="",
        modified="",
        lat=lat,
        lon=lon,
        report_url=str(props.get("url") or ""),
        feed="usgs",
        magnitude=float(magnitude),
        pager_alert=pager_alert,
        event_time=datetime.fromtimestamp(time_ms / 1000, tz=timezone.utc),
        source_ids=source_ids,
    )
