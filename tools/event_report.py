"""Render filtered history events into a shareable PDF summary report.

Used by the History page's *Download PDF report* button. Everything is drawn
with ReportLab from live database rows — no screenshots, no external assets.
"""

from __future__ import annotations

import io
from collections import Counter
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _uncompressed_canvas(*args, **kwargs):
    """Keep page streams uncompressed so the PDF stays text-searchable."""
    kwargs["pageCompression"] = 0
    return Canvas(*args, **kwargs)

TITLE = "Level-Crossing Risk Monitor - Event Report"
RISK_COLOURS = {
    "SAFE": colors.HexColor("#3ecf8e"),
    "CAUTION": colors.HexColor("#f2b544"),
    "HIGH RISK": colors.HexColor("#f2556d"),
}


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Body9", parent=styles["BodyText"], fontSize=9.5, leading=13.5))
    styles.add(ParagraphStyle("Meta", parent=styles["BodyText"], fontSize=8.5, leading=12,
                              textColor=colors.HexColor("#55606b")))
    styles.add(ParagraphStyle("Section", parent=styles["Heading2"], fontSize=11.5, leading=15,
                              spaceBefore=10, spaceAfter=5))
    return styles


def _kpi_table(summary: dict, styles) -> Table:
    cells = [
        ("Events", str(summary.get("events", 0))),
        ("HIGH RISK", str(summary.get("high", 0))),
        ("CAUTION", str(summary.get("caution", 0))),
        ("Zone entries", str(summary.get("entries", 0))),
        ("With approach", str(summary.get("approach", 0))),
    ]
    data = [[Paragraph(f"<b>{label}</b>", styles["Body9"]) for label, _ in cells],
            [Paragraph(value, styles["Body9"]) for _, value in cells]]
    table = Table(data, colWidths=3.4 * cm, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c8d0d8")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def _event_rows(rows, styles) -> Table | None:
    header = ["Time", "Event", "Risk", "Objects", "Source", "Explanation"]
    data = [[Paragraph(f"<b>{column}</b>", styles["Body9"]) for column in header]]
    for row in rows[:120]:  # keep the PDF readable; the header states the cap
        data.append([
            Paragraph(str(row.get("timestamp", "")).replace("T", " "), styles["Body9"]),
            Paragraph(str(row.get("event_type", "")), styles["Body9"]),
            Paragraph(str(row.get("risk_level", "")), styles["Body9"]),
            Paragraph(str(row.get("objects", "")), styles["Body9"]),
            Paragraph(str(row.get("source", "")), styles["Body9"]),
            Paragraph(str(row.get("reason", ""))[:180], styles["Body9"]),
        ])
    table = Table(data, colWidths=[3.0 * cm, 2.0 * cm, 2.0 * cm, 2.4 * cm, 2.8 * cm, 6.0 * cm],
                  repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d0d8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f8")]),
    ]))
    return table


def build_event_report(rows, *, source_note: str = "All events") -> bytes:
    """Return the PDF as bytes for a Streamlit download button."""
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, title=TITLE,
        leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    styles = _styles()

    counter = Counter(str(row.get("risk_level", "")) for row in rows)
    summary = {
        "events": len(rows),
        "high": counter.get("HIGH RISK", 0),
        "caution": counter.get("CAUTION", 0),
        "entries": sum(1 for row in rows if row.get("event_type") == "ZONE_ENTRY"),
        "approach": sum(1 for row in rows if row.get("approach")),
    }

    story = [
        Paragraph(f"<b>{TITLE}</b>", styles["Title"]),
        Paragraph("Project ISET_IP - 028 · educational computer-vision prototype · "
                  "not certified railway safety equipment", styles["Meta"]),
        Paragraph(f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · "
                  f"scope: {source_note} · shows up to 120 most recent events",
                  styles["Meta"]),
        Spacer(1, 8),
        _kpi_table(summary, styles),
        Paragraph("Risk-level mix", styles["Section"]),
        Paragraph(
            "Scores rank attention (0-100): SAFE 0-24, CAUTION 25-74, HIGH RISK 75-100. "
            "Factors include zone occupancy, sustained dwell, vulnerable road users, "
            "objects moving towards the zone and the optional approach-sensor input.",
            styles["Body9"]),
        Spacer(1, 4),
    ]
    table = _event_rows(rows, styles)
    if table is not None:
        story.append(KeepTogether([Paragraph("Recorded events", styles["Section"]), Spacer(1, 3)]))
        story.append(table)
    else:
        story.append(Paragraph("No events matched the current filters.", styles["Body9"]))

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Limitations: single camera, general-purpose YOLO weights, lightweight tracking, "
        "no train detection and no functional-safety certification. See PROJECT_REPORT.md.",
        styles["Meta"]))
    document.build(story, canvasmaker=_uncompressed_canvas)
    return buffer.getvalue()
