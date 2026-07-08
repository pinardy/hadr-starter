from datetime import datetime, timezone

from sitrep.model import ALERT_LEVEL_SEVERITY, NormalizedEvent
from sitrep.usgs import pager_severity


def make_gdacs_event(alert_level: str, name: str, **overrides) -> NormalizedEvent:
    fields = dict(
        hazard="EQ",
        name=name,
        country="Japan",
        iso3="JPN",
        alert_level=alert_level,
        alert_score=1.5,
        severity=ALERT_LEVEL_SEVERITY[alert_level],
        event_id=1,
        episode_id=1,
        glide="",
        from_date="2026-07-08T00:00:00",
        to_date="2026-07-08T00:00:00",
        modified="2026-07-08T01:00:00",
        lat=35.0,
        lon=139.0,
        report_url="https://www.gdacs.org/report.aspx?eventid=1",
        feed="gdacs",
        magnitude=None,
        pager_alert=None,
        event_time=datetime(2026, 7, 8, 0, 0, tzinfo=timezone.utc),
        source_ids=("1",),
    )
    fields.update(overrides)
    return NormalizedEvent(**fields)


def make_usgs_quake(name: str = "M 6.2 - near Tokyo", **overrides) -> NormalizedEvent:
    magnitude = overrides.pop("magnitude", 6.2)
    pager_alert = overrides.pop("pager_alert", None)
    fields = dict(
        hazard="EQ",
        name=name,
        country="Japan",
        iso3="",
        alert_level="",
        alert_score=0.0,
        severity=pager_severity(pager_alert, magnitude),
        event_id=0,
        episode_id=0,
        glide="",
        from_date="",
        to_date="",
        modified="",
        lat=35.0,
        lon=139.0,
        report_url="https://earthquake.usgs.gov/earthquakes/eventpage/us6000test",
        feed="usgs",
        magnitude=magnitude,
        pager_alert=pager_alert,
        event_time=datetime(2026, 7, 8, 0, 0, tzinfo=timezone.utc),
        source_ids=("us6000test", "ci123"),
    )
    fields.update(overrides)
    return NormalizedEvent(**fields)
