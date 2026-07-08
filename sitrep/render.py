"""Render deduplicated incidents into the self-contained sitrep dashboard."""

from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from sitrep.model import Incident, Severity

SGT = ZoneInfo("Asia/Singapore")

SEVERITY_COLORS = {
    Severity.CRITICAL: "#c0392b",
    Severity.HIGH: "#d97b0d",
    Severity.WATCH: "#b8960c",
}

SHOWN = (Severity.CRITICAL, Severity.HIGH, Severity.WATCH)

FEED_LABELS = {"gdacs": "GDACS", "usgs": "USGS"}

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
<p class="meta">Generated {generated} SGT · sources: GDACS + USGS · alert levels are automated
model estimates, not confirmed impact</p>
{body}
<footer>{footer}</footer>
</main>
</body>
</html>
"""

_TRUSTED_LINK_PREFIXES = (
    "https://www.gdacs.org",
    "https://earthquake.usgs.gov",
)


def render_sitrep(incidents: list[Incident], generated_at: datetime) -> str:
    shown = {sev: [i for i in incidents if i.severity is sev] for sev in SHOWN}
    tracked_count = len(incidents) - sum(len(v) for v in shown.values())
    local = generated_at.astimezone(SGT)

    if any(shown.values()):
        body = "".join(_section(sev.value, shown[sev]) for sev in SHOWN)
    else:
        body = '<p class="quiet">No Critical, High or Watch incidents in the current picture.</p>'

    footer = (
        f"{tracked_count} further incident(s) at Tracked level are not shown. "
        f'Data: <a href="https://www.gdacs.org/">GDACS</a> (EU/UN) and '
        f'<a href="https://earthquake.usgs.gov/">USGS</a>, deduplicated.'
    )
    return _PAGE.format(
        date=html.escape(local.strftime("%d %b %Y")),
        generated=html.escape(local.strftime("%a %d %b %Y, %H:%M")),
        body=body,
        footer=footer,
    )


def _section(title: str, incidents: list[Incident]) -> str:
    if not incidents:
        return ""
    ranked = sorted(incidents, key=lambda i: (-i.alert_score, -(i.magnitude or 0)))
    items = "\n".join(_incident_card(i) for i in ranked)
    return f"<h2>{title} ({len(incidents)})</h2>\n{items}\n"


def _incident_card(incident: Incident) -> str:
    primary = incident.primary
    color = SEVERITY_COLORS[incident.severity]
    where = primary.country or "multiple / offshore"
    if primary.iso3:
        where += f" ({primary.iso3})"

    facts = [html.escape(primary.hazard_label), html.escape(where)]
    if incident.magnitude is not None:
        facts.append(f"M {incident.magnitude:g}")
    if primary.alert_level:
        facts.append(f"alert score {incident.alert_score:g}")
    facts.append(
        f"PAGER {html.escape(incident.pager_alert)}"
        if incident.pager_alert
        else "impact estimate pending"
        if primary.feed == "usgs"
        else ""
    )
    if primary.glide:
        facts.append(f"GLIDE {html.escape(primary.glide)}")

    links = " · ".join(
        f'<a href="{html.escape(e.report_url, quote=True)}">{FEED_LABELS.get(e.feed, e.feed)}</a>'
        for e in incident.events
        if e.report_url.startswith(_TRUSTED_LINK_PREFIXES)
    )
    dates = (
        f"<p>{html.escape(primary.from_date)} → {html.escape(primary.to_date)} (UTC) · "
        if primary.from_date
        else f"<p>{primary.event_time:%Y-%m-%dT%H:%M:%S} (UTC) · "
        if primary.event_time
        else "<p>"
    )
    return (
        f'<div class="event">\n'
        f'<h3><span class="chip" style="background:{color}">{incident.severity.value}</span>'
        f"{html.escape(primary.name)}"
        f'<span class="tag">model estimate</span></h3>\n'
        f"<p>{' · '.join(f for f in facts if f)}</p>\n"
        f"{dates}sources: {links}</p>\n"
        f"</div>"
    )
