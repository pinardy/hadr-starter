from datetime import datetime, timedelta, timezone

from sitrep.model import Severity
from sitrep.resolve import resolve
from tests.conftest import make_gdacs_event, make_usgs_quake

T0 = datetime(2026, 7, 8, 0, 0, tzinfo=timezone.utc)


def test_same_quake_in_both_feeds_merges_to_one_incident():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    usgs = make_usgs_quake("M 6.2 - near Tokyo", magnitude=6.2)
    incidents = resolve([gdacs], [usgs])
    assert len(incidents) == 1
    assert incidents[0].feeds == ["gdacs", "usgs"]
    # display prefers GDACS context, magnitude prefers the instrument reading
    assert incidents[0].primary is gdacs
    assert incidents[0].magnitude == 6.2


def test_severity_is_max_across_sources():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    usgs = make_usgs_quake(magnitude=6.2, pager_alert="orange")
    assert resolve([gdacs], [usgs])[0].severity is Severity.CRITICAL


def test_distant_quake_stays_separate():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    far = make_usgs_quake("M 6.2 - Chile", lat=-30.0, lon=-71.0)
    incidents = resolve([gdacs], [far])
    assert len(incidents) == 2


def test_time_window_gate():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    late = make_usgs_quake(event_time=T0 + timedelta(minutes=11))
    assert len(resolve([gdacs], [late])) == 2
    inside = make_usgs_quake(event_time=T0 + timedelta(minutes=9))
    assert len(resolve([gdacs], [inside])) == 1


def test_magnitude_gate():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=5.0)
    other = make_usgs_quake(magnitude=5.6)
    assert len(resolve([gdacs], [other])) == 2


def test_match_is_one_to_one():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    first = make_usgs_quake("first", magnitude=6.2)
    second = make_usgs_quake("second", magnitude=6.0)
    incidents = resolve([gdacs], [first, second])
    assert len(incidents) == 2
    assert sorted(len(i.events) for i in incidents) == [1, 2]


def test_closest_in_time_wins():
    gdacs = make_gdacs_event("Green", "Earthquake in Japan", magnitude=6.1)
    near = make_usgs_quake("near", event_time=T0 + timedelta(minutes=1))
    nearer = make_usgs_quake("nearer", event_time=T0 + timedelta(seconds=10))
    incidents = resolve([gdacs], [near, nearer])
    merged = next(i for i in incidents if len(i.events) == 2)
    assert merged.events[1].name == "nearer"


def test_non_eq_hazards_never_absorb_quakes():
    flood = make_gdacs_event("Orange", "Flood in Japan", hazard="FL", magnitude=None)
    usgs = make_usgs_quake()
    incidents = resolve([flood], [usgs])
    assert len(incidents) == 2
