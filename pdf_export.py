"""100% local PDF generator for the Smart Health Trend Report with embedded trend graphs."""

from __future__ import annotations

import io
from datetime import datetime
from typing import List

from fpdf import FPDF
from fpdf.fonts import FontFace
from PIL import Image, ImageDraw

from trend_ai import (
    BiomarkerTrend,
    BodySystemSummary,
    generate_biomarker_smart_finding,
    generate_local_ai_summary,
)


def _safe(text: str) -> str:
    """Ensure text is Latin-1 safe for built-in Helvetica PDF fonts."""
    replacements = {
        "—": "-",
        "–": "-",
        "→": "->",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "μ": "u",
        "µ": "u",
        "≤": "<=",
        "≥": ">=",
        "²": "2",
        "•": "-",
        "…": "...",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _render_trend_chart_png(trend: BiomarkerTrend, width: int = 720, height: int = 220) -> bytes:
    """Render a crisp, lightweight PNG trend chart with reference band using Pillow."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    pad_l, pad_r, pad_t, pad_b = 64, 28, 26, 36
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    values = [v for _, v, _, _ in trend.history]
    dates = [d for d, _, _, _ in trend.history]
    statuses = [s for _, _, _, s in trend.history]

    # Determine Y bounds including reference range
    y_candidates = list(values)
    if trend.ref_low is not None:
        y_candidates.append(trend.ref_low)
    if trend.ref_high is not None:
        y_candidates.append(trend.ref_high)
    y_min = min(y_candidates)
    y_max = max(y_candidates)
    span = max(y_max - y_min, abs(y_max) * 0.15, 1.0)
    y_min_p = y_min - span * 0.18
    y_max_p = y_max + span * 0.22

    def to_y(val: float) -> float:
        return pad_t + plot_h * (1.0 - (val - y_min_p) / max(y_max_p - y_min_p, 1e-6))

    # Plot frame
    draw.rectangle([pad_l, pad_t, pad_l + plot_w, pad_t + plot_h], fill=(255, 251, 247), outline=(253, 186, 116), width=1)

    # Shaded green healthy reference band
    if trend.ref_low is not None and trend.ref_high is not None:
        y_top = max(pad_t, min(pad_t + plot_h, to_y(trend.ref_high)))
        y_bot = max(pad_t, min(pad_t + plot_h, to_y(trend.ref_low)))
        draw.rectangle([pad_l + 1, y_top, pad_l + plot_w - 1, y_bot], fill=(220, 244, 224))
        draw.line([(pad_l, y_top), (pad_l + plot_w, y_top)], fill=(46, 125, 50), width=1)
        draw.line([(pad_l, y_bot), (pad_l + plot_w, y_bot)], fill=(46, 125, 50), width=1)
        draw.text((pad_l + 6, y_top + 2), f"Healthy: {trend.ref_low:g}-{trend.ref_high:g} {trend.unit}", fill=(27, 94, 32))
    elif trend.ref_high is not None:
        y_top = max(pad_t, min(pad_t + plot_h, to_y(trend.ref_high)))
        draw.rectangle([pad_l + 1, y_top, pad_l + plot_w - 1, pad_t + plot_h - 1], fill=(220, 244, 224))
        draw.line([(pad_l, y_top), (pad_l + plot_w, y_top)], fill=(46, 125, 50), width=1)
        draw.text((pad_l + 6, y_top + 2), f"Target <= {trend.ref_high:g} {trend.unit}", fill=(27, 94, 32))
    elif trend.ref_low is not None:
        y_bot = max(pad_t, min(pad_t + plot_h, to_y(trend.ref_low)))
        draw.rectangle([pad_l + 1, pad_t + 1, pad_l + plot_w - 1, y_bot], fill=(220, 244, 224))
        draw.line([(pad_l, y_bot), (pad_l + plot_w, y_bot)], fill=(46, 125, 50), width=1)
        draw.text((pad_l + 6, pad_t + 4), f"Target >= {trend.ref_low:g} {trend.unit}", fill=(27, 94, 32))

    # Y-axis tick labels (3 ticks)
    for frac in (0.0, 0.5, 1.0):
        yv = y_min_p + frac * (y_max_p - y_min_p)
        yp = to_y(yv)
        draw.line([(pad_l - 4, yp), (pad_l, yp)], fill=(120, 120, 120), width=1)
        draw.text((6, yp - 6), f"{yv:.1f}", fill=(80, 80, 80))

    # X positions
    n = len(values)
    if n == 1:
        xs = [pad_l + plot_w / 2.0]
    else:
        margin_x = 36.0
        usable_w = max(plot_w - 2 * margin_x, 10.0)
        xs = [pad_l + margin_x + (i / (n - 1)) * usable_w for i in range(n)]

    pts = [(xs[i], to_y(values[i])) for i in range(n)]

    # Orange trend line
    if n >= 2:
        draw.line(pts, fill=(232, 93, 4), width=3)

    # Points + value labels + date labels
    for i, (px, py) in enumerate(pts):
        st_lbl = statuses[i]
        color = (211, 47, 47) if st_lbl == "OUT OF RANGE" else ((232, 93, 4) if st_lbl == "BORDERLINE" else (46, 125, 50))
        r = 6
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color, outline=(255, 255, 255), width=2)
        draw.text((px - 14, max(pad_t + 2, py - 18)), f"{values[i]:g}", fill=(30, 30, 30))
        draw.text((px - 22, pad_t + plot_h + 8), dates[i].strftime("%d %b %y"), fill=(60, 60, 60))

    # Chart title
    draw.text((pad_l, 6), _safe(f"{trend.canonical_name} ({trend.unit}) - {trend.trend_label}"), fill=(154, 52, 18))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _ReportPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(154, 52, 18)
        self.cell(0, 8, "Local AI Smart Health Trend Report (100% On-Device)", align="R")
        self.ln(10)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(
            0,
            10,
            f"Educational report generated locally on {datetime.now().strftime('%d %b %Y %H:%M')} | Page {self.page_no()}",
            align="C",
        )


def build_smart_report_pdf(
    patient_name: str,
    report_names: List[str],
    trends: List[BiomarkerTrend],
    systems: List[BodySystemSummary],
) -> bytes:
    """Generate a complete Smart Health Trend Report PDF with embedded graphs in memory."""
    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Title Banner (Orange Theme)
    pdf.set_fill_color(232, 93, 4)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(pdf.epw, 14, _safe("Smart Health Trend Report"), fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(pdf.epw, 6, _safe(f"Patient: {patient_name}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(pdf.epw, 6, _safe(f"Reports Analyzed ({len(report_names)}): {', '.join(report_names)}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(pdf.epw, 6, _safe(f"Biomarkers Tracked: {len(trends)} across {len(systems)} Body Systems"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Executive Summary
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(194, 65, 12)
    pdf.cell(pdf.epw, 8, _safe("1. Overall AI Health Summary"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(35, 35, 35)
    pdf.set_font("Helvetica", "", 10)
    summary_md = generate_local_ai_summary(trends, systems)
    summary_clean = summary_md.replace("### ", "").replace("**", "").replace("*", "")
    pdf.multi_cell(pdf.epw, 5.5, _safe(summary_clean), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Body Systems Summary (Detailed with Values & Trends)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(194, 65, 12)
    pdf.cell(pdf.epw, 8, _safe("2. Body System Health Overview"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    trends_by_sys = {}
    for t in trends:
        trends_by_sys.setdefault(t.body_system, []).append(t)

    for s in systems:
        if pdf.get_y() > 230:
            pdf.add_page()

        if s.status == "NEEDS ATTENTION":
            pdf.set_text_color(183, 28, 28)
            pdf.set_fill_color(255, 245, 245)
        elif s.status == "NEEDS MONITORING":
            pdf.set_text_color(230, 81, 0)
            pdf.set_fill_color(255, 244, 235)
        else:
            pdf.set_text_color(27, 94, 32)
            pdf.set_fill_color(240, 253, 244)

        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(
            pdf.epw,
            7,
            _safe(f"{s.body_system}  [{s.status}]  (Latest: {s.latest_date.strftime('%d %b %Y')})"),
            fill=True,
            new_x="LMARGIN",
            new_y="NEXT",
        )

        pdf.set_text_color(35, 35, 35)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(pdf.epw, 5, _safe(s.headline), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9.2)
        pdf.multi_cell(
            pdf.epw,
            4.8,
            _safe(
                f"{s.narrative} Summary counts: {s.in_range_count} In Range, "
                f"{s.borderline_count} Borderline, {s.out_of_range_count} Out of Range "
                f"({s.improved_count} Improved, {s.worsened_count} Worsened)."
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1)

        # Compact parameter table for this body system (auto-wrapped cells via fpdf2 table)
        sys_items = trends_by_sys.get(s.body_system, [])
        if sys_items:
            pdf.set_font("Helvetica", "", 8.0)
            pdf.set_text_color(35, 35, 35)
            headings_style = FontFace(emphasis="BOLD", color=(154, 52, 18), fill_color=(253, 230, 208))
            with pdf.table(
                col_widths=(26, 21, 21, 13, 19),
                headings_style=headings_style,
                line_height=4.8,
                padding=1.5,
                borders_layout="ALL",
            ) as table:
                hdr = table.row()
                for h in ("Parameter", "Previous", "Latest", "Ref Range", "Status / Trend"):
                    hdr.cell(_safe(h))

                for item in sys_items:
                    if item.num_points >= 2:
                        pd_dt, pd_val, _, _ = item.history[-2]
                        prev_s = f"{pd_val:g} {item.unit} ({pd_dt.strftime('%d %b %y')})"
                    else:
                        prev_s = "-"
                    lat_s = f"{item.latest_value:g} {item.unit} ({item.latest_date.strftime('%d %b %y')})"
                    if item.ref_low is not None and item.ref_high is not None:
                        ref_s = f"{item.ref_low:g}-{item.ref_high:g}"
                    elif item.ref_high is not None:
                        ref_s = f"<= {item.ref_high:g}"
                    elif item.ref_low is not None:
                        ref_s = f">= {item.ref_low:g}"
                    else:
                        ref_s = "-"
                    st_s = f"{item.latest_status} / {item.trend_label}"

                    row = table.row()
                    for v in (item.canonical_name, prev_s, lat_s, ref_s, st_s):
                        row.cell(_safe(v))

        pdf.ln(3.5)

    # Every Biomarker's Trend Graph & Smart Finding
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(194, 65, 12)
    pdf.cell(pdf.epw, 8, _safe("3. Attribute-by-Attribute Trend Graphs & Smart Findings"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    for t in trends:
        # Keep header + finding + chart together on the same page
        if pdf.get_y() > 195:
            pdf.add_page()

        pdf.set_fill_color(255, 244, 235)
        pdf.set_text_color(154, 52, 18)
        pdf.set_font("Helvetica", "B", 10.5)
        header_line = f"{t.canonical_name} ({t.body_system})  |  Status: {t.latest_status}  |  Trend: {t.trend_label}"
        pdf.cell(pdf.epw, 7, _safe(header_line), fill=True, new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9.2)
        pdf.set_text_color(45, 55, 72)
        finding = generate_biomarker_smart_finding(t)
        pdf.multi_cell(pdf.epw, 4.8, _safe(f"Smart Finding: {finding}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)

        chart_png = _render_trend_chart_png(t)
        pdf.image(io.BytesIO(chart_png), x=pdf.l_margin, w=pdf.epw * 0.92)
        pdf.ln(4)

    # Disclaimer
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(
        pdf.epw,
        4.5,
        _safe(
            "Disclaimer: This report was generated 100% locally on your device for educational and "
            "informational purposes only. It is not a medical diagnosis. Please consult a qualified "
            "healthcare professional for personalised clinical advice."
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    return bytes(pdf.output())
