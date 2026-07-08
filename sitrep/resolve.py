"""Entity resolution: fold per-feed observations into deduplicated Incidents.

GDACS earthquake events are NEIC/USGS-derived, so every significant quake
arrives from both feeds by construction (prd.html §2). EVENTS4APP exposes no
upstream USGS id, so the merge is spatiotemporal: same hazard, event time
within ±10 minutes, epicentres within 100 km, magnitudes within 0.5 when both
are known. Matching is one-to-one — a GDACS event absorbs at most one USGS
observation; the rest become their own incidents.
"""

from __future__ import annotations

from datetime import timedelta
from math import asin, cos, radians, sin, sqrt

from sitrep.model import Incident, NormalizedEvent

TIME_WINDOW = timedelta(minutes=10)
MAX_DISTANCE_KM = 100.0
MAGNITUDE_TOLERANCE = 0.5

_EARTH_RADIUS_KM = 6371.0


def resolve(
    gdacs_events: list[NormalizedEvent], usgs_quakes: list[NormalizedEvent]
) -> list[Incident]:
    incidents = [Incident(events=[event]) for event in gdacs_events]
    candidates = [i for i in incidents if i.primary.hazard == "EQ"]

    # Assign globally by smallest time gap, not in feed order — otherwise an
    # earlier-listed quake can claim an incident that a closer quake owns.
    pairs: list[tuple[timedelta, int, Incident]] = []
    for index, quake in enumerate(usgs_quakes):
        for incident in candidates:
            delta = _match_delta(quake, incident.primary)
            if delta is not None:
                pairs.append((delta, index, incident))
    pairs.sort(key=lambda pair: pair[0])

    taken_quakes: set[int] = set()
    taken_incidents: set[int] = set()
    for _, index, incident in pairs:
        if index in taken_quakes or id(incident) in taken_incidents:
            continue
        incident.events.append(usgs_quakes[index])
        taken_quakes.add(index)
        taken_incidents.add(id(incident))

    incidents.extend(
        Incident(events=[quake])
        for index, quake in enumerate(usgs_quakes)
        if index not in taken_quakes
    )
    return incidents


def _match_delta(
    quake: NormalizedEvent, event: NormalizedEvent
) -> timedelta | None:
    """Time gap between the observations if they pass all gates, else None."""
    if quake.event_time is None or event.event_time is None:
        return None
    delta = abs(quake.event_time - event.event_time)
    if delta > TIME_WINDOW:
        return None
    if None in (quake.lat, quake.lon, event.lat, event.lon):
        return None
    if _haversine_km(quake.lat, quake.lon, event.lat, event.lon) > MAX_DISTANCE_KM:
        return None
    if (
        quake.magnitude is not None
        and event.magnitude is not None
        and abs(quake.magnitude - event.magnitude) > MAGNITUDE_TOLERANCE
    ):
        return None
    return delta


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * asin(sqrt(a))
