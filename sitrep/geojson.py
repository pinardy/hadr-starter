"""Shared defensive GeoJSON decoding for all feed clients.

Feeds occasionally serve HTTP 200 with NULL-filled or truncated payloads
(GDACS documents glitch windows; see prd.html §7). Anything unusable raises
FeedError so no caller ever renders from a half-parsed feed.
"""

from __future__ import annotations

import json


class FeedError(Exception):
    """The feed response is unusable in its entirety."""


def decode_payload(payload: bytes, feed: str) -> dict:
    if b"\x00" in payload:
        raise FeedError(f"{feed} payload contains NULL bytes (known glitch window)")
    try:
        raw = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FeedError(f"{feed} payload is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("features"), list):
        raise FeedError(f"{feed} payload is not a GeoJSON FeatureCollection")
    return raw
