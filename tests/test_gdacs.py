import json
from pathlib import Path

import pytest
import requests

from sitrep.gdacs import FeedError, decode_payload, fetch_events, parse_events
from sitrep.model import ALERT_LEVEL_SEVERITY

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture():
    return decode_payload((FIXTURES / "gdacs_events.json").read_bytes())


def test_fixture_parses_completely():
    raw = load_fixture()
    events = parse_events(raw)
    # every feature in the captured real payload is well-formed
    assert len(events) == len(raw["features"]) > 0


def test_parsed_events_hold_invariants():
    for event in parse_events(load_fixture()):
        assert event.alert_level in ALERT_LEVEL_SEVERITY
        assert event.severity is ALERT_LEVEL_SEVERITY[event.alert_level]
        assert event.event_id > 0
        assert event.hazard
        assert event.report_url.startswith("https://www.gdacs.org")


def test_garbage_payload_raises_feed_error():
    payload = (FIXTURES / "gdacs_garbage.bin").read_bytes()
    with pytest.raises(FeedError):
        decode_payload(payload)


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
        decode_payload(payload)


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
