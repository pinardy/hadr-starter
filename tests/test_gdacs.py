import json
from datetime import timezone
from pathlib import Path

import pytest
import requests

from sitrep.gdacs import FeedError, fetch_events, parse_events
from sitrep.geojson import decode_payload
from sitrep.model import ALERT_LEVEL_SEVERITY

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture():
    return decode_payload((FIXTURES / "gdacs_events.json").read_bytes(), feed="GDACS")


def test_fixture_parses_completely():
    raw = load_fixture()
    events = parse_events(raw)
    # every feature in the captured real payload is well-formed
    assert len(events) == len(raw["features"]) > 0


def test_parsed_events_hold_invariants():
    for event in parse_events(load_fixture()):
        assert event.feed == "gdacs"
        assert event.alert_level in ALERT_LEVEL_SEVERITY
        assert event.severity is ALERT_LEVEL_SEVERITY[event.alert_level]
        assert event.event_id > 0
        assert event.hazard
        assert event.report_url.startswith("https://www.gdacs.org")
        assert event.event_time is not None
        assert event.event_time.tzinfo is timezone.utc
        assert event.source_ids == (str(event.event_id),)


def test_earthquakes_carry_magnitude_other_hazards_do_not():
    events = parse_events(load_fixture())
    quakes = [e for e in events if e.hazard == "EQ"]
    assert quakes and all(4.0 < e.magnitude < 10.0 for e in quakes)
    assert all(e.magnitude is None for e in events if e.hazard != "EQ")


def test_garbage_payload_raises_feed_error():
    payload = (FIXTURES / "gdacs_garbage.bin").read_bytes()
    with pytest.raises(FeedError):
        decode_payload(payload, feed="GDACS")


@pytest.mark.parametrize(
    "payload",
    [
        b"not json at all",
        b"[]",
        b'{"type": "FeatureCollection"}',
        b'{"features": "nope"}',
        "épisode".encode("utf-16"),
    ],
)
def test_malformed_collections_raise_feed_error(payload):
    with pytest.raises(FeedError):
        decode_payload(payload, feed="GDACS")


def test_network_error_raises_feed_error(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(FeedError, match="GDACS fetch failed"):
        fetch_events()


def test_broken_feature_is_skipped_not_fatal():
    raw = load_fixture()
    good = raw["features"][0]
    missing_alert = json.loads(json.dumps(good))
    del missing_alert["properties"]["alertlevel"]
    events = parse_events(
        {"features": [good, missing_alert, "junk", {"properties": None}]}
    )
    assert len(events) == 1
    assert events[0].event_id == good["properties"]["eventid"]
