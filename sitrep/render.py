"""Render normalised events into the self-contained sitrep dashboard."""

from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from sitrep.model import NormalizedEvent, Severity

SGT = ZoneInfo("Asia/Singapore")

SEVERITY_COLORS = {
    Severity.CRITICAL: "#c0392b",
    Severity.HIGH: "#d97b0d",
}

_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HADR Sitrep — {date}</title>
<style>
  body {{ margin: 0; background: #fff; color: #1a1f24;
         font: 16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width: 760px; margin: 0 auto; padding: 2.5rem 1.5rem 4rem; }}
  h1 {{ font-size: 1.6rem; margin: 0 0 .2rem; }}
  .meta {{ color: #5c6670; font-size: .9rem; margin: 0 0 2rem; }}
  h2 {{ font-size: 1.1rem; margin: 2rem 0 .6rem; }}
  .event {{ border: 1px solid #e3e7ea; border-radius: 8px; padding: .9rem 1.1rem; margin: .7rem 0; }}
  .event h3 {{ margin: 0 0 .3rem; font-size: 1rem; }}
  .event p {{ margin: .15rem 0; font-size: .92rem; color: #3a434b; }}
  .chip {{ display: inline-block; padding: .05em .55em; border-radius: 999px;
           font-size: .78rem; font-weight: 600; color: #fff; margin-right: .5em; }}
  .tag {{ display: inline-block; padding: .05em .5em; border-radius: 4px; font-size: .75rem;
          background: #f2f4f6; color: #5c6670; margin-left: .5em; }}
  .quiet {{ color: #5c6670; }}
  a {{ color: #0b5cab; }}
  footer {{ margin-top: 2.5rem; color: #5c6670; font-size: .88rem;
            border-top: 1px solid #e3e7ea; padding-top: 1rem; }}
</style>
</head>
<body>
<main>
<h1>HADR Morning Sitrep</h1>
<p class="meta">Generated {generated} SGT · source: GDACS · alert levels are automated model
estimates, not confirmed impact</p>
{body}
<footer>{footer}</footer>
</main>
</body>
</html>
"""


def render_sitrep(events: list[NormalizedEvent], generated_at: datetime) -> str:
    critical = [e for e in events if e.severity is Severity.CRITICAL]
    high = [e for e in events if e.severity is Severity.HIGH]
    tracked_count = len(events) - len(critical) - len(high)
    local = generated_at.astimezone(SGT)

    if critical or high:
        body = _section("Critical", critical) + _section("High", high)
    else:
        body = '<p class="quiet">No Critical or High events in the current GDACS picture.</p>'

    footer = (
        f"{tracked_count} further event(s) at Green alert level are tracked but not shown. "
        f'Data: <a href="https://www.gdacs.org/">GDACS</a> (EU/UN), automated multi-hazard alerts.'
    )
    return _PAGE.format(
        date=html.escape(local.strftime("%d %b %Y")),
        generated=html.escape(local.strftime("%a %d %b %Y, %H:%M")),
        body=body,
        footer=footer,
    )


def _section(title: str, events: list[NormalizedEvent]) -> str:
    if not events:
        return ""
    items = "\n".join(_event_card(e) for e in sorted(events, key=lambda e: -e.alert_score))
    return f"<h2>{title} ({len(events)})</h2>\n{items}\n"


def _event_card(event: NormalizedEvent) -> str:
    color = SEVERITY_COLORS[event.severity]
    where = event.country or "multiple / offshore"
    if event.iso3:
        where += f" ({event.iso3})"
    link = (
        f'<a href="{html.escape(event.report_url, quote=True)}">GDACS report</a>'
        if event.report_url.startswith("https://www.gdacs.org")
        else ""
    )
    glide = f" · GLIDE {html.escape(event.glide)}" if event.glide else ""
    return (
        f'<div class="event">\n'
        f'<h3><span class="chip" style="background:{color}">{event.severity.value}</span>'
        f"{html.escape(event.name)}"
        f'<span class="tag">model estimate</span></h3>\n'
        f"<p>{html.escape(event.hazard_label)} · {html.escape(where)} · "
        f"alert score {event.alert_score:g}{glide}</p>\n"
        f"<p>{html.escape(event.from_date)} → {html.escape(event.to_date)} (UTC) · {link}</p>\n"
        f"</div>"
    )
