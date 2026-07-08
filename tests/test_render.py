import re
from datetime import datetime, timezone

from sitrep.model import ALERT_LEVEL_SEVERITY, NormalizedEvent
from sitrep.render import render_sitrep

GENERATED = datetime(2026, 7, 8, 0, 30, tzinfo=timezone.utc)


def make_event(alert_level: str, name: str, **overrides) -> NormalizedEvent:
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
    )
    fields.update(overrides)
    return NormalizedEvent(**fields)


def test_orange_and_red_shown_green_hidden():
    events = [
        make_event("Red", "Red Cyclone"),
        make_event("Orange", "Orange Flood"),
        make_event("Green", "Green Quake"),
    ]
    html = render_sitrep(events, GENERATED)
    assert "Red Cyclone" in html
    assert "Orange Flood" in html
    assert "Green Quake" not in html
    assert "1 further event(s) at Green alert level" in html
    # event dates are feed values, labelled UTC to avoid misreading as SGT
    assert "(UTC)" in html


def test_green_only_renders_quiet_line():
    html = render_sitrep([make_event("Green", "Green Quake")], GENERATED)
    assert "No Critical or High events" in html
    assert "1 further event(s) at Green alert level" in html


def test_generated_stamp_is_sgt():
    html = render_sitrep([], GENERATED)
    # 00:30 UTC == 08:30 Asia/Singapore
    assert "08:30" in html and "SGT" in html


def test_confidence_tag_and_escaping():
    html = render_sitrep([make_event("Red", 'Cyclone <b>"X"</b> & co')], GENERATED)
    assert "model estimate" in html
    assert "<b>" not in html.split("<main>")[1].replace("</b>", "")
    assert "&amp; co" in html


def test_output_is_self_contained():
    html = render_sitrep([make_event("Red", "Red Cyclone")], GENERATED)
    external = re.findall(r'https?://[^"<\s]+', html)
    assert external, "expected at least the GDACS links"
    assert all("gdacs.org" in url for url in external)
