"""Normalised event model — the only shape that crosses module boundaries."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    # Watch needs escalation detection / USGS signals (Slices 2-3); defined now
    # so the scale in prd.html §3 is stable from the start.
    WATCH = "Watch"
    TRACKED = "Tracked"


# Severity derives from the event-level alertlevel, never episodealertlevel
# (prd.html §2: episode churn updates the record, only event-level colour
# changes are reportable).
ALERT_LEVEL_SEVERITY: dict[str, Severity] = {
    "Red": Severity.CRITICAL,
    "Orange": Severity.HIGH,
    "Green": Severity.TRACKED,
}

HAZARD_NAMES: dict[str, str] = {
    "EQ": "Earthquake",
    "TC": "Tropical cyclone",
    "FL": "Flood",
    "VO": "Volcano",
    "WF": "Wildfire",
    "DR": "Drought",
}


@dataclass(frozen=True)
class NormalizedEvent:
    hazard: str
    name: str
    country: str
    iso3: str
    alert_level: str
    alert_score: float
    severity: Severity
    event_id: int
    episode_id: int
    glide: str
    from_date: str
    to_date: str
    modified: str
    lat: float | None
    lon: float | None
    report_url: str

    @property
    def hazard_label(self) -> str:
        return HAZARD_NAMES.get(self.hazard, self.hazard)
