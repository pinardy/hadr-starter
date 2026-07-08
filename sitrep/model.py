"""Normalised event and incident models — the only shapes that cross module
boundaries. NormalizedEvent is one feed's observation; Incident is the
deduplicated group of observations describing one real-world disaster."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Severity(Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    WATCH = "Watch"
    TRACKED = "Tracked"


_SEVERITY_RANK = {
    Severity.CRITICAL: 3,
    Severity.HIGH: 2,
    Severity.WATCH: 1,
    Severity.TRACKED: 0,
}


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
    feed: str = "gdacs"
    magnitude: float | None = None
    pager_alert: str | None = None
    event_time: datetime | None = None
    source_ids: tuple[str, ...] = ()

    @property
    def hazard_label(self) -> str:
        return HAZARD_NAMES.get(self.hazard, self.hazard)


@dataclass
class Incident:
    """One real-world disaster, cited by one or more feed observations."""

    events: list[NormalizedEvent] = field(default_factory=list)

    @property
    def primary(self) -> NormalizedEvent:
        # GDACS carries the richer multi-hazard context; prefer it for display
        for event in self.events:
            if event.feed == "gdacs":
                return event
        return self.events[0]

    @property
    def severity(self) -> Severity:
        return max((e.severity for e in self.events), key=_SEVERITY_RANK.__getitem__)

    @property
    def feeds(self) -> list[str]:
        seen: list[str] = []
        for event in self.events:
            if event.feed not in seen:
                seen.append(event.feed)
        return seen

    @property
    def magnitude(self) -> float | None:
        # prefer the instrument reading (USGS) over GDACS's copy of it
        for event in sorted(self.events, key=lambda e: e.feed != "usgs"):
            if event.magnitude is not None:
                return event.magnitude
        return None

    @property
    def pager_alert(self) -> str | None:
        for event in self.events:
            if event.pager_alert is not None:
                return event.pager_alert
        return None

    @property
    def alert_score(self) -> float:
        return max(e.alert_score for e in self.events)
