"""Local AI Health Records Comparator & Trend Analyzer (Streamlit App).

100% On-Device Privacy: Consumer health records are parsed and analyzed strictly
in local memory on the user's machine. Zero cloud API calls are made.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Dict, List

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pdf_export import build_smart_report_pdf
from pdf_parser import LabMeasurement, parse_csv_report, parse_pdf_report
from trend_ai import (
    BiomarkerTrend,
    BodySystemSummary,
    analyze_trends,
    detect_clinical_patterns,
    generate_biomarker_smart_finding,
    generate_doctor_questions,
    generate_local_ai_summary,
    summarize_body_systems,
)

st.set_page_config(
    page_title="Local AI Health Records Trend Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Styling (Matching spambase-classifier Orange Theme) ---
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #fff4eb 0%, #ffffff 42%, #fff4eb 100%);
    }
    section[data-testid="stSidebar"] {
        background-color: #fff4eb !important;
        border-right: 1px solid #fdba74 !important;
    }
    h1, h2, h3, h4 {
        color: #9a3412 !important;
    }
    div[data-testid="stMetric"] {
        background-color: #fff4eb !important;
        border: 1px solid #fdba74 !important;
        border-left: 5px solid #e85d04 !important;
        border-radius: 10px !important;
        padding: 10px 14px !important;
    }
    div[data-testid="stMetricLabel"] p {
        color: #9a3412 !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #9a3412 !important;
    }
    .hero-banner {
        background: linear-gradient(90deg, #e85d04 0%, #c2410c 100%);
        color: #ffffff;
        padding: 18px 22px;
        border-radius: 12px;
        margin-bottom: 16px;
        box-shadow: 0 4px 12px rgba(232, 93, 4, 0.18);
    }
    .hero-banner h1 {
        color: #ffffff !important;
        margin: 0 0 6px 0;
        font-size: 1.85rem;
    }
    .hero-banner p {
        color: #fff4eb;
        margin: 0;
        font-size: 0.95rem;
    }
    .privacy-badge {
        background: #ffffff;
        color: #9a3412;
        border: 1px solid #fdba74;
        border-left: 5px solid #e85d04;
        border-radius: 10px;
        padding: 8px 12px;
        font-size: 0.86rem;
        font-weight: 600;
        margin-bottom: 12px;
    }
    .sys-card {
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 12px;
        border: 1px solid #fdba74;
        border-left: 5px solid #e85d04;
        background: #fff4eb;
    }
    .sys-attention { border-left-color: #d32f2f; background: #fff5f5; border-color: #fca5a5; }
    .sys-monitor { border-left-color: #e85d04; background: #fff4eb; border-color: #fdba74; }
    .sys-ideal { border-left-color: #2e7d32; background: #f0fdf4; border-color: #86efac; }
    .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .b-red { background: #ffcdd2; color: #b71c1c; }
    .b-amber { background: #ffedd5; color: #9a3412; }
    .b-green { background: #c8e6c9; color: #1b5e20; }
    .b-gray { background: #eceff1; color: #37474f; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _status_badge(status: str) -> str:
    if status in ("OUT OF RANGE", "WORSENED", "NEEDS ATTENTION"):
        return f'<span class="badge b-red">{status}</span>'
    if status in ("BORDERLINE", "NEEDS MONITORING"):
        return f'<span class="badge b-amber">{status}</span>'
    if status in ("IN RANGE", "IMPROVED", "IDEAL HEALTH"):
        return f'<span class="badge b-green">{status}</span>'
    return f'<span class="badge b-gray">{status}</span>'


def _plot_biomarker_trend(trend: BiomarkerTrend, show_forecast: bool = True) -> go.Figure:
    dates = [d for d, _, _, _ in trend.history]
    values = [v for _, v, _, _ in trend.history]
    reports = [r for _, _, r, _ in trend.history]
    statuses = [s for _, _, _, s in trend.history]

    fig = go.Figure()

    # Reference range shaded band
    if trend.ref_low is not None and trend.ref_high is not None:
        fig.add_hrect(
            y0=trend.ref_low,
            y1=trend.ref_high,
            fillcolor="rgba(46, 125, 50, 0.12)",
            line_width=0,
            annotation_text=f"Healthy Range ({trend.ref_low:g}–{trend.ref_high:g} {trend.unit})",
            annotation_position="top left",
        )
    elif trend.ref_high is not None:
        fig.add_hline(
            y=trend.ref_high,
            line_dash="dot",
            line_color="green",
            annotation_text=f"Upper Limit: {trend.ref_high:g}",
        )
    elif trend.ref_low is not None:
        fig.add_hline(
            y=trend.ref_low,
            line_dash="dot",
            line_color="green",
            annotation_text=f"Lower Limit: {trend.ref_low:g}",
        )

    # Actual readings
    marker_colors = [
        "#d32f2f" if s == "OUT OF RANGE" else ("#f57c00" if s == "BORDERLINE" else "#2e7d32")
        for s in statuses
    ]
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines+markers+text",
            name="Lab Reading",
            text=[f"{v:g}" for v in values],
            textposition="top center",
            line=dict(color="#EA580C", width=3),
            marker=dict(size=11, color=marker_colors, line=dict(width=1.5, color="white")),
            customdata=list(zip(reports, statuses)),
            hovertemplate=(
                "<b>%{x|%d %b %Y}</b><br>"
                f"Value: %{{y:g}} {trend.unit}<br>"
                "Report: %{customdata[0]}<br>"
                "Status: %{customdata[1]}<extra></extra>"
            ),
        )
    )

    # Optional scikit-learn 60-day forecast
    if show_forecast and trend.forecast_60d is not None and len(dates) >= 2:
        future_dt = dates[-1] + timedelta(days=60)
        fig.add_trace(
            go.Scatter(
                x=[dates[-1], future_dt],
                y=[values[-1], trend.forecast_60d],
                mode="lines+markers+text",
                name="60-Day ML Projection",
                text=["", f"{trend.forecast_60d:.1f}"],
                textposition="top center",
                line=dict(color="#7b1fa2", width=2, dash="dash"),
                marker=dict(size=9, symbol="diamond", color="#7b1fa2"),
            )
        )

    fig.update_layout(
        title=dict(
            text=f"{trend.canonical_name} ({trend.unit}) — {trend.trend_label}",
            x=0,
            xanchor="left",
            font=dict(size=14, color="#9a3412"),
        ),
        xaxis_title="Report Date",
        yaxis_title=trend.unit,
        height=370,
        margin=dict(l=20, r=20, t=58, b=20),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5),
        hovermode="x unified",
    )
    return fig


def _plot_mini_sparkline(trend: BiomarkerTrend) -> go.Figure:
    """Compact mini trend chart for the Smart Health Overview cards."""
    dates = [d for d, _, _, _ in trend.history]
    values = [v for _, v, _, _ in trend.history]
    statuses = [s for _, _, _, s in trend.history]
    marker_colors = [
        "#d32f2f" if s == "OUT OF RANGE" else ("#e85d04" if s == "BORDERLINE" else "#2e7d32")
        for s in statuses
    ]
    fig = go.Figure()
    if trend.ref_low is not None and trend.ref_high is not None:
        fig.add_hrect(y0=trend.ref_low, y1=trend.ref_high, fillcolor="rgba(46, 125, 50, 0.12)", line_width=0)
    elif trend.ref_high is not None:
        fig.add_hline(y=trend.ref_high, line_dash="dot", line_color="green")
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines+markers+text",
            text=[f"{v:g}" for v in values],
            textposition="top center",
            line=dict(color="#e85d04", width=2.5),
            marker=dict(size=8, color=marker_colors, line=dict(width=1, color="white")),
            hovertemplate="%{x|%d %b %Y}: <b>%{y:g} " + trend.unit + "</b><extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(text=f"{trend.canonical_name} ({trend.unit})", font=dict(size=12, color="#9a3412")),
        height=165,
        margin=dict(l=10, r=10, t=28, b=10),
        xaxis=dict(showgrid=False, tickformat="%b %y"),
        yaxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.06)"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.7)",
        showlegend=False,
    )
    return fig


def _load_workspace_samples() -> List[LabMeasurement]:
    """Load the anonymized demo blood test PDFs from sample_reports/."""
    base = Path(__file__).parent / "sample_reports"
    sample_files = [
        "Demo_Report_May2026.pdf",
        "Demo_Report_Sep2026.pdf",
        "Demo_Report_Oct2026.pdf",
    ]
    all_m: List[LabMeasurement] = []
    for fname in sample_files:
        fpath = base / fname
        if fpath.exists():
            all_m.extend(parse_pdf_report(fpath.read_bytes(), fname))
    return all_m


# --- Sidebar ---
with st.sidebar:
    st.title("📊 Health Trend AI")
    st.markdown(
        '<div class="privacy-badge">🔒 100% On-Device & Private<br>'
        "Your reports never leave your computer. Zero cloud API calls.</div>",
        unsafe_allow_html=True,
    )

    if "uploaded_reports" not in st.session_state:
        st.session_state["uploaded_reports"] = {}
    if "uploader_key" not in st.session_state:
        st.session_state["uploader_key"] = 0

    uploaded_files = st.file_uploader(
        "Upload Multiple Health Reports (PDF / CSV)",
        type=["pdf", "csv"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state['uploader_key']}",
        help="Upload 2 or more blood test reports to compare values and generate trends.",
    )

    if uploaded_files:
        st.session_state["use_samples"] = False
        for uf in uploaded_files:
            if uf.name not in st.session_state["uploaded_reports"]:
                raw = uf.read()
                if uf.name.lower().endswith(".pdf"):
                    st.session_state["uploaded_reports"][uf.name] = parse_pdf_report(raw, uf.name)
                elif uf.name.lower().endswith(".csv"):
                    st.session_state["uploaded_reports"][uf.name] = parse_csv_report(raw, uf.name)

    if st.session_state["uploaded_reports"]:
        st.caption(
            f"**Loaded ({len(st.session_state['uploaded_reports'])}):** "
            + ", ".join(st.session_state["uploaded_reports"].keys())
        )

    col_clear, col_demo = st.columns(2)
    with col_clear:
        if st.button("🗑️ Clear All", use_container_width=True):
            st.session_state["uploaded_reports"] = {}
            st.session_state["use_samples"] = False
            st.session_state["uploader_key"] += 1
            st.rerun()
    with col_demo:
        if st.button("📂 Load Demo", use_container_width=True):
            st.session_state["uploaded_reports"] = {}
            st.session_state["use_samples"] = True
            st.session_state["uploader_key"] += 1
            st.rerun()

    st.divider()
    st.subheader("⚙️ Settings")
    st.caption("Runs 100% offline — your health data never leaves your system.")
    mask_pii = st.checkbox("Mask Patient Name (De-identify)", value=False)
    show_forecast = st.checkbox("Show 60-Day Trend Projection", value=False)


# --- Header (Orange Hero Banner matching spambase-classifier) ---
st.markdown(
    """
    <div class="hero-banner">
        <h1>📊 AI Health Records Comparator & Trend Analyzer</h1>
        <p>Compare multiple blood test reports over time, track every biomarker's trend with local ML,
        and generate SmartReport-style body-system findings — 100% offline on your system.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Parse Reports ---
measurements: List[LabMeasurement] = []
source_label = ""

if st.session_state.get("uploaded_reports"):
    for _fname, _ms in st.session_state["uploaded_reports"].items():
        measurements.extend(_ms)
    source_label = f"{len(st.session_state['uploaded_reports'])} uploaded report(s)"
elif st.session_state.get("use_samples", True):
    with st.spinner("Loading anonymized sample blood test reports..."):
        measurements = _load_workspace_samples()
    source_label = "Anonymized Demo Reports (May 2026, Sep 2026, Oct 2026)"

if not measurements:
    st.info(
        "👆 Upload **2 or more blood test PDFs or CSVs** in the left sidebar, "
        "or click **📂 Load Sample Reports from Folder** to try it immediately with the reports in this folder."
    )
    st.stop()

# Optional PII masking
if mask_pii:
    for m in measurements:
        m.patient_name = "Patient (Masked)"

# --- Run Local ML & AI Trend Engine ---
trends = analyze_trends(measurements)
systems = summarize_body_systems(trends)
report_names = sorted({m.report_name for m in measurements})
patient_display = measurements[0].patient_name

# Sidebar Filters
with st.sidebar:
    st.divider()
    st.subheader("🔎 Filters")
    all_systems = sorted({t.body_system for t in trends})
    selected_systems = st.multiselect("Body Systems", all_systems, default=all_systems)
    only_multi = st.checkbox("Only show multi-report trends (≥ 2 dates)", value=False)

filtered_trends = [
    t
    for t in trends
    if t.body_system in selected_systems and (not only_multi or t.num_points >= 2)
]

# --- Top KPI Strip ---
multi_count = sum(1 for t in trends if t.num_points >= 2)
improved_count = sum(1 for t in trends if t.trend_label == "IMPROVED")
worsened_count = sum(1 for t in trends if t.trend_label == "WORSENED")
out_count = sum(1 for t in trends if t.latest_status == "OUT OF RANGE")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Patient", patient_display)
k2.metric("Reports Analyzed", len(report_names))
k3.metric("Biomarkers Tracked", len(trends), f"{multi_count} multi-date")
k4.metric("Improving Trends", improved_count)
k5.metric("Worsening / Out of Range", f"{worsened_count} / {out_count}")

pdf_bytes = build_smart_report_pdf(patient_display, report_names, filtered_trends or trends, systems)
st.download_button(
    "📄 Download Full Smart Trend Report (PDF)",
    data=pdf_bytes,
    file_name="Smart_Health_Trend_Report.pdf",
    mime="application/pdf",
    type="primary",
)

# --- Main Tabs ---
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "📋 Smart Health Overview",
        "📈 Interactive Trend Explorer",
        "📊 Side-by-Side Comparison",
        "🤖 Local AI Clinical Insights",
        "🧾 Extracted Data",
    ]
)

# TAB 1: Smart Health Overview
with tab1:
    st.markdown(generate_local_ai_summary(trends, systems))
    st.divider()
    st.subheader("Your Body Systems — Simplified")

    cols = st.columns(2)
    trends_by_sys: Dict[str, List[BiomarkerTrend]] = {}
    for t in trends:
        trends_by_sys.setdefault(t.body_system, []).append(t)

    for idx, s in enumerate(systems):
        css_cls = (
            "sys-attention"
            if s.status == "NEEDS ATTENTION"
            else ("sys-monitor" if s.status == "NEEDS MONITORING" else "sys-ideal")
        )
        sys_trends = trends_by_sys.get(s.body_system, [])
        key_trends = [t for t in sys_trends if t.latest_status != "IN RANGE"] or sys_trends[:4]
        key_trends = key_trends[:6]

        table_rows = []
        for kt in key_trends:
            if kt.num_points >= 2:
                prev_d, prev_v, _, _ = kt.history[-2]
                prev_str = f"{prev_v:g} {kt.unit} ({prev_d.strftime('%d %b %y')})"
            else:
                prev_str = "—"
            latest_str = f"{kt.latest_value:g} {kt.unit} ({kt.latest_date.strftime('%d %b %y')})"
            table_rows.append(
                {
                    "Parameter": kt.canonical_name,
                    "Previous": prev_str,
                    "Latest": latest_str,
                    "Trend": kt.trend_label,
                }
            )
        card_df = pd.DataFrame(table_rows)

        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="sys-card {css_cls}" style="margin-bottom:8px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <h4 style="margin:0;">{s.body_system}</h4>
                            {_status_badge(s.status)}
                        </div>
                        <p style="margin:6px 0 4px 0;font-weight:600;">{s.headline}</p>
                        <p style="margin:0 0 6px 0;font-size:0.86rem;color:#37474f;">{s.narrative}</p>
                        <div style="font-size:0.78rem;color:#546e7a;">
                            In Range: <b>{s.in_range_count}</b> &nbsp;|&nbsp;
                            Borderline: <b>{s.borderline_count}</b> &nbsp;|&nbsp;
                            Out of Range: <b>{s.out_of_range_count}</b> &nbsp;|&nbsp;
                            Latest: {s.latest_date.strftime('%d %b %Y')}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                selection = st.dataframe(
                    card_df,
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    key=f"overview_tbl_{idx}_{s.body_system}",
                )

                sel_rows = selection.selection.rows if selection and selection.selection else []
                chosen_idx = sel_rows[0] if sel_rows else 0
                if key_trends:
                    chosen_kt = key_trends[chosen_idx]
                    st.plotly_chart(
                        _plot_mini_sparkline(chosen_kt),
                        use_container_width=True,
                        config={"displayModeBar": False, "responsive": True},
                        key=f"overview_spark_{idx}_{s.body_system}_{chosen_kt.canonical_name}",
                    )

# TAB 2: Interactive Trend Explorer
with tab2:
    st.subheader("Biomarker Trends & Smart Findings (Every Attribute)")
    if not filtered_trends:
        st.warning("No biomarkers match the current sidebar filters.")
    else:
        default_idx = 0
        names = [
            f"{t.canonical_name} ({t.body_system}) — {t.trend_label} [{t.num_points} pts]"
            for t in filtered_trends
        ]
        chosen = st.selectbox("Quick Jump to a Specific Biomarker", names, index=default_idx)
        chosen_trend = filtered_trends[names.index(chosen)]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("First Reading", f"{chosen_trend.first_value:g} {chosen_trend.unit}", chosen_trend.first_date.strftime("%d %b %Y"))
        c2.metric("Latest Reading", f"{chosen_trend.latest_value:g} {chosen_trend.unit}", f"{chosen_trend.pct_change:+.1f}%")
        c3.metric("Rate (per 30 days)", f"{chosen_trend.slope_per_30d:+.2f} {chosen_trend.unit}")
        c4.metric("Status / Trend", chosen_trend.latest_status, chosen_trend.trend_label)

        st.info(f"**Smart Finding:** {generate_biomarker_smart_finding(chosen_trend)}")
        if chosen_trend.description:
            st.caption(f"ℹ️ {chosen_trend.description}")

        st.plotly_chart(
            _plot_biomarker_trend(chosen_trend, show_forecast=show_forecast),
            use_container_width=True,
            config={"displayModeBar": False, "responsive": True},
            key=f"focused_chart_{chosen_trend.canonical_name}",
        )

        # Full Attribute-by-Attribute Trends & Smart Findings
        st.divider()
        st.subheader(f"All Tracked Attributes ({len(filtered_trends)}) — Trends & Smart Findings")
        grid_cols = st.columns(2)
        for i, t in enumerate(filtered_trends):
            with grid_cols[i % 2]:
                with st.container(border=True):
                    st.markdown(
                        f"**{t.canonical_name}** ({t.body_system}) &nbsp; "
                        f"{_status_badge(t.latest_status)} {_status_badge(t.trend_label)}",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Smart Finding:** {generate_biomarker_smart_finding(t)}")
                    st.plotly_chart(
                        _plot_biomarker_trend(t, show_forecast=show_forecast),
                        use_container_width=True,
                        config={"displayModeBar": False, "responsive": True},
                        key=f"all_attr_chart_{i}_{t.canonical_name}",
                    )

# TAB 3: Side-by-Side Comparison Matrix
with tab3:
    st.subheader("Side-by-Side Report Comparison Matrix")
    rows = []
    all_dates = sorted({m.report_date.strftime("%Y-%m-%d") for m in measurements})
    for t in filtered_trends:
        row: Dict[str, object] = {
            "Body System": t.body_system,
            "Biomarker": t.canonical_name,
            "Unit": t.unit,
            "Ref Range": (
                f"{t.ref_low:g}–{t.ref_high:g}"
                if (t.ref_low is not None and t.ref_high is not None)
                else (f"<= {t.ref_high:g}" if t.ref_high is not None else (f">= {t.ref_low:g}" if t.ref_low is not None else "—"))
            ),
        }
        hist_map = {d.strftime("%Y-%m-%d"): v for d, v, _, _ in t.history}
        for dt_str in all_dates:
            row[dt_str] = hist_map.get(dt_str, None)
        row["Change (%)"] = round(t.pct_change, 1) if t.num_points >= 2 else None
        row["Trend"] = t.trend_label
        row["Latest Status"] = t.latest_status
        rows.append(row)

    comp_df = pd.DataFrame(rows)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    csv_bytes = comp_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Comparison Table (CSV)",
        data=csv_bytes,
        file_name="health_trends_comparison.csv",
        mime="text/csv",
    )

# TAB 4: Local AI Clinical Insights (100% Offline, Lightweight, Instant)
with tab4:
    st.subheader("Clinical Trend Insights")
    st.caption("Runs 100% offline — your health data never leaves your system.")

    st.markdown(generate_local_ai_summary(trends, systems))

    patterns = detect_clinical_patterns(trends)
    if patterns:
        st.divider()
        st.subheader("🔍 Detected Cross-Biomarker Patterns")
        for title, explanation in patterns:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(explanation)

    st.divider()
    st.subheader("🚨 Priority Markers to Discuss with Your Doctor")
    priority_items = [t for t in trends if t.latest_status != "IN RANGE"]
    if not priority_items:
        st.success("All tracked biomarkers are currently within their reference ranges!")
    else:
        for t in priority_items[:12]:
            st.markdown(
                f"- **{t.canonical_name}** ({t.body_system}) — {_status_badge(t.latest_status)} {_status_badge(t.trend_label)}: "
                f"{generate_biomarker_smart_finding(t)}",
                unsafe_allow_html=True,
            )

    st.divider()
    st.subheader("💬 Suggested Questions for Your Next Doctor Visit")
    for q in generate_doctor_questions(trends):
        st.markdown(f"- {q}")

# TAB 5: Extracted Data
with tab5:
    st.subheader("Extracted Lab Measurements (Verification)")
    raw_df = pd.DataFrame(
        [
            {
                "Report File": m.report_name,
                "Report Date": m.report_date.strftime("%Y-%m-%d"),
                "Body System": m.body_system,
                "Biomarker": m.canonical_name,
                "Raw Lab Label": m.raw_name,
                "Value": m.value,
                "Unit": m.unit,
                "Ref Low": m.ref_low,
                "Ref High": m.ref_high,
                "Status": m.status,
            }
            for m in measurements
        ]
    )
    st.dataframe(raw_df, use_container_width=True, hide_index=True)
