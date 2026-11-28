"""Render PROJECT_REPORT.md to reports/project_report.pdf."""

from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "PROJECT_REPORT.md"
TARGET = ROOT / "reports" / "project_report.pdf"


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', text)
    return text


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("ReportBody", parent=styles["BodyText"], fontSize=9.5, leading=14,
                              spaceAfter=6))
    styles.add(ParagraphStyle("ReportH1", parent=styles["Heading1"], fontSize=14, leading=18,
                              spaceBefore=12, spaceAfter=8, textColor=colors.HexColor("#111827")))
    styles.add(ParagraphStyle("ReportH2", parent=styles["Heading2"], fontSize=11, leading=15,
                              spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1f2937")))
    styles.add(ParagraphStyle("ReportBullet", parent=styles["BodyText"], fontSize=9.5,
                              leading=13, leftIndent=14, bulletIndent=4, spaceAfter=3))
    styles.add(ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=18, leading=22,
                              spaceAfter=8))
    return styles


def table_rows(rows: list[str], styles):
    cleaned = []
    for row in rows:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        cleaned.append([Paragraph(inline(cell), styles["ReportBody"]) for cell in cells])
    if not cleaned:
        return None
    table = Table(cleaned, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def main() -> Path:
    if not SOURCE.is_file():
        raise SystemExit(f"Report source not found: {SOURCE}")
    styles = build_styles()
    story: list = []
    pending_table: list[str] = []
    paragraph: list[str] = []

    def flush_paragraph():
        if paragraph:
            story.append(Paragraph(inline(" ".join(paragraph)), styles["ReportBody"]))
            paragraph.clear()

    def flush_table():
        nonlocal pending_table
        if pending_table:
            table = table_rows(pending_table, styles)
            if table is not None:
                story.extend([table, Spacer(1, 8)])
            pending_table = []

    for raw in SOURCE.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line.startswith("|"):
            flush_paragraph()
            pending_table.append(line)
            continue
        flush_table()
        if not line.strip():
            flush_paragraph()
            continue
        if line.startswith("# "):
            flush_paragraph()
            story.extend([Paragraph(inline(line[2:]), styles["ReportTitle"]), Spacer(1, 6)])
        elif line.startswith("## "):
            flush_paragraph()
            story.append(Paragraph(inline(line[3:]), styles["ReportH1"]))
        elif line.startswith("### "):
            flush_paragraph()
            story.append(Paragraph(inline(line[4:]), styles["ReportH2"]))
        elif line.startswith(("- ", "1. ", "2. ", "3. ", "4. ", "5. ", "6. ", "7. ", "8. ")):
            flush_paragraph()
            story.append(Paragraph(inline(line[2:].strip()), styles["ReportBullet"], bulletText="•"))
        elif line.startswith("> "):
            flush_paragraph()
            story.append(Paragraph(f"<i>{inline(line[2:])}</i>", styles["ReportBody"]))
        elif line.strip() in {"---", "```"}:
            flush_paragraph()
            if line.strip() == "---":
                story.append(Spacer(1, 8))
        else:
            paragraph.append(line.strip())
    flush_paragraph()
    flush_table()

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(
        str(TARGET), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="Intelligent Unmanned Level-Crossing Risk Monitor",
        author="ISET_IP - 028",
    ).build(story)
    return TARGET


if __name__ == "__main__":
    print(main())
