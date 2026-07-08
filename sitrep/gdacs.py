"""GDACS feed client: fetch and parse EVENTS4APP GeoJSON into normalised events.

Individual broken features are skipped with a warning; an unusable collection
raises FeedError (see sitrep.geojson) — the caller must never render a sitrep
from a half-parsed feed.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import requests

from sitrep.geojson import FeedError, decode_payload
from sitrep.model import ALERT_LEVEL_SEVERITY, NormalizedEvent

EVENTS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/EVENTS4APP"

log = logging.getLogger(__name__)

__all__ = ["EVENTS_URL", "FeedError", "fetch_events", "parse_events"]


def fetch_events(url: str = EVENTS_URL, timeout: int = 30) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise FeedError(f"GDACS fetch failed: {exc}") from exc
    return decode_payload(response.content, feed="GDACS")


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

    from_date = str(props.get("fromdate") or "")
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
        from_date=from_date,
        to_date=str(props.get("todate") or ""),
        modified=str(props.get("datemodified") or ""),
        lat=lat,
        lon=lon,
        report_url=str(urls.get("report") or ""),
        feed="gdacs",
        magnitude=_magnitude(props, hazard),
        pager_alert=None,
        event_time=_event_time(from_date),
        source_ids=(str(event_id),),
    )


def _magnitude(props: dict, hazard: object) -> float | None:
    # severitydata.severity is only a magnitude for earthquakes; for other
    # hazards it is wind speed, discharge, etc.
    if hazard != "EQ":
        return None
    severity_data = props.get("severitydata")
    if isinstance(severity_data, dict) and isinstance(
        severity_data.get("severity"), (int, float)
    ):
        return float(severity_data["severity"])
    return None


def _event_time(from_date: str) -> datetime | None:
    # EVENTS4APP fromdate is a naive ISO string in UTC
    try:
        return datetime.fromisoformat(from_date).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
