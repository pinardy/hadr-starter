import re
from datetime import datetime, timezone

from sitrep.model import Incident
from sitrep.render import render_sitrep
from tests.conftest import make_gdacs_event, make_usgs_quake

GENERATED = datetime(2026, 7, 8, 0, 30, tzinfo=timezone.utc)


def one(event) -> Incident:
    return Incident(events=[event])


def test_critical_high_watch_shown_tracked_hidden():
    incidents = [
        one(make_gdacs_event("Red", "Red Cyclone", hazard="TC", magnitude=None)),
        one(make_gdacs_event("Orange", "Orange Flood", hazard="FL", magnitude=None)),
        one(make_usgs_quake("Watch Quake", magnitude=6.5)),
        one(make_gdacs_event("Green", "Green Quake")),
    ]
    html = render_sitrep(incidents, GENERATED)
    assert "Red Cyclone" in html
    assert "Orange Flood" in html
    assert "Watch Quake" in html
    assert "Green Quake" not in html
    assert "1 further incident(s) at Tracked level" in html
    # event dates are feed values, labelled UTC to avoid misreading as SGT
    assert "(UTC)" in html


def test_tracked_only_renders_quiet_line():
    html = render_sitrep([one(make_gdacs_event("Green", "Green Quake"))], GENERATED)
    assert "No Critical, High or Watch incidents" in html
    assert "1 further incident(s) at Tracked level" in html


def test_merged_incident_cites_both_sources_once():
    incident = Incident(
        events=[
            make_gdacs_event("Orange", "Earthquake in Japan", magnitude=6.1),
            make_usgs_quake(magnitude=6.2, pager_alert="yellow"),
        ]
    )
    html = render_sitrep([incident], GENERATED)
    assert html.count('<div class="event">') == 1
    assert ">GDACS</a>" in html and ">USGS</a>" in html
    assert "M 6.2" in html  # instrument magnitude preferred
    assert "PAGER yellow" in html


def test_pager_pending_labelled_for_usgs_only_quakes():
    html = render_sitrep([one(make_usgs_quake(magnitude=6.5))], GENERATED)
    assert "impact estimate pending" in html


def test_generated_stamp_is_sgt():
    html = render_sitrep([], GENERATED)
    # 00:30 UTC == 08:30 Asia/Singapore
    assert "08:30" in html and "SGT" in html


def test_confidence_tag_and_escaping():
    incident = one(make_gdacs_event("Red", 'Cyclone <b>"X"</b> & co'))
    html = render_sitrep([incident], GENERATED)
    assert "model estimate" in html
    assert "&amp; co" in html
    assert 'Cyclone <b>"X"</b>' not in html


def test_output_is_self_contained():
    incidents = [
        Incident(
            events=[
                make_gdacs_event("Red", "Red Quake", magnitude=6.1),
                make_usgs_quake(magnitude=6.2),
            ]
        )
    ]
    html = render_sitrep(incidents, GENERATED)
    external = re.findall(r'https?://[^"<\s]+', html)
    assert external, "expected at least the source links"
    assert all("gdacs.org" in url or "earthquake.usgs.gov" in url for url in external)
