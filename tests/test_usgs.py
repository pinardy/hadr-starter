from datetime import timezone
from pathlib import Path

import pytest
import requests

from sitrep.geojson import FeedError, decode_payload
from sitrep.model import Severity
from sitrep.usgs import MIN_MAGNITUDE, fetch_quakes, pager_severity, parse_quakes

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture():
    return decode_payload((FIXTURES / "usgs_45_week.json").read_bytes(), feed="USGS")


def test_fixture_parses_and_holds_invariants():
    quakes = parse_quakes(load_fixture())
    assert quakes
    for quake in quakes:
        assert quake.feed == "usgs"
        assert quake.hazard == "EQ"
        assert quake.magnitude >= MIN_MAGNITUDE
        assert quake.severity is pager_severity(quake.pager_alert, quake.magnitude)
        assert quake.event_time is not None
        assert quake.event_time.tzinfo is timezone.utc
        assert quake.source_ids
        assert quake.report_url.startswith("https://earthquake.usgs.gov")


@pytest.mark.parametrize(
    ("pager_alert", "magnitude", "expected"),
    [
        ("red", 5.0, Severity.CRITICAL),
        ("orange", 5.0, Severity.CRITICAL),
        ("yellow", 5.0, Severity.HIGH),
        (None, 6.5, Severity.WATCH),  # PAGER pending on a big quake
        ("green", 6.5, Severity.TRACKED),  # PAGER verdict beats magnitude
        (None, 5.9, Severity.TRACKED),
    ],
)
def test_pager_severity_mapping(pager_alert, magnitude, expected):
    assert pager_severity(pager_alert, magnitude) is expected


def test_sub_threshold_and_non_earthquake_dropped():
    raw = load_fixture()
    template = raw["features"][0]

    small = _with(template, mag=4.4)
    explosion = _with(template, type="explosion")
    keeper = _with(template, mag=4.5)
    quakes = parse_quakes({"features": [small, explosion, keeper]})
    assert len(quakes) == 1
    assert quakes[0].magnitude == 4.5


def test_broken_feature_is_skipped_not_fatal():
    raw = load_fixture()
    good = raw["features"][0]
    no_mag = _with(good, mag=None)
    quakes = parse_quakes({"features": [good, no_mag, "junk", {"properties": 3}]})
    assert len(quakes) == 1


def test_network_error_raises_feed_error(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(FeedError, match="USGS fetch failed"):
        fetch_quakes()


def _with(feature: dict, **props) -> dict:
    import json

    copy = json.loads(json.dumps(feature))
    copy["properties"].update(props)
    return copy
