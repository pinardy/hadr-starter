"""GDACS feed client: fetch and parse EVENTS4APP GeoJSON into normalised events.

GDACS intermittently serves HTTP 200 with NULL-filled or truncated payloads
(prd.html §7), so anything malformed raises FeedError — the caller must never
render a sitrep from a half-parsed feed. Individual broken features are
skipped with a warning; a broken collection is fatal.
"""

from __future__ import annotations

import json
import logging

import requests

from sitrep.model import ALERT_LEVEL_SEVERITY, NormalizedEvent

EVENTS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/EVENTS4APP"

log = logging.getLogger(__name__)


class FeedError(Exception):
    """The feed response is unusable in its entirety."""


def fetch_events(url: str = EVENTS_URL, timeout: int = 30) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise FeedError(f"GDACS fetch failed: {exc}") from exc
    return decode_payload(response.content)


def decode_payload(payload: bytes) -> dict:
    if b"\x00" in payload:
        raise FeedError("GDACS payload contains NULL bytes (known glitch window)")
    try:
        raw = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FeedError(f"GDACS payload is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("features"), list):
        raise FeedError("GDACS payload is not a GeoJSON FeatureCollection")
    return raw


def parse_events(raw: dict) -> list[NormalizedEvent]:
    events = []
    for feature in raw["features"]:
        event = _parse_feature(feature)
        if event is not None:
            events.append(event)
    return events


def _parse_feature(feature: object) -> NormalizedEvent | None:
    if not isinstance(feature, dict):
        log.warning("skipping non-dict feature")
        return None
    props = feature.get("properties")
    if not isinstance(props, dict):
        log.warning("skipping feature without properties")
        return None

    alert_level = str(props.get("alertlevel") or "").capitalize()
    severity = ALERT_LEVEL_SEVERITY.get(alert_level)
    event_id = props.get("eventid")
    hazard = props.get("eventtype")
    if severity is None or event_id is None or not hazard:
        log.warning(
            "skipping feature missing alertlevel/eventid/eventtype: %s",
            {k: props.get(k) for k in ("eventtype", "eventid", "alertlevel")},
        )
        return None

    lat = lon = None
    geometry = feature.get("geometry")
    if isinstance(geometry, dict):
        coordinates = geometry.get("coordinates")
        if isinstance(coordinates, list) and len(coordinates) >= 2:
            lon, lat = coordinates[0], coordinates[1]

    urls = props.get("url") if isinstance(props.get("url"), dict) else {}
    return NormalizedEvent(
        hazard=str(hazard),
        name=str(props.get("name") or f"{hazard} event {event_id}"),
        country=str(props.get("country") or ""),
        iso3=str(props.get("iso3") or ""),
        alert_level=alert_level,
        alert_score=float(props.get("alertscore") or 0.0),
        severity=severity,
        event_id=int(event_id),
        episode_id=int(props.get("episodeid") or 0),
        glide=str(props.get("glide") or ""),
        from_date=str(props.get("fromdate") or ""),
        to_date=str(props.get("todate") or ""),
        modified=str(props.get("datemodified") or ""),
        lat=lat,
        lon=lon,
        report_url=str(urls.get("report") or ""),
    )
