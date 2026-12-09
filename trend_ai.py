"""100% On-Device AI & ML Health Trend Engine.

Zero cloud API calls:
- Uses scikit-learn LinearRegression for trend velocity & 60-day forecasting.
- Computes SmartReport-style Body System health status (IDEAL HEALTH / NEEDS MONITORING / NEEDS ATTENTION).
- Classifies each biomarker's trend (IMPROVED / WORSENED / STABLE / SINGLE RECORD).
- Optionally connects ONLY to localhost Ollama (127.0.0.1:11434) if the user runs a local LLM.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from biomarker_catalog import CATALOG_BY_NAME
from pdf_parser import LabMeasurement


@dataclass
class BiomarkerTrend:
    canonical_name: str
    body_system: str
    unit: str
    description: str
    ref_low: Optional[float]
    ref_high: Optional[float]
    direction: str
    num_points: int
    first_date: datetime
    latest_date: datetime
    first_value: float
    latest_value: float
    abs_change: float
    pct_change: float
    slope_per_30d: float
    forecast_60d: Optional[float]
    latest_status: str  # IN RANGE, BORDERLINE, OUT OF RANGE
    trend_label: str  # IMPROVED, WORSENED, STABLE, SINGLE RECORD
    history: List[Tuple[datetime, float, str, str]]  # (date, value, report_name, status)


@dataclass
class BodySystemSummary:
    body_system: str
    status: str  # IDEAL HEALTH, NEEDS MONITORING, NEEDS ATTENTION
    in_range_count: int
    borderline_count: int
    out_of_range_count: int
    improved_count: int
    worsened_count: int
    latest_date: datetime
    headline: str
    narrative: str
    key_markers: List[str]


def _distance_from_range(
    value: float,
    low: Optional[float],
    high: Optional[float],
    direction: str,
) -> float:
    """Return 0.0 if inside healthy target, else positive distance outside range."""
    if direction == "lower_better" and high is not None:
        return max(0.0, value - high)
    if direction == "higher_better" and low is not None:
        return max(0.0, low - value)
    if low is not None and value < low:
        return low - value
    if high is not None and value > high:
        return value - high
    return 0.0


def _classify_trend(
    first_val: float,
    latest_val: float,
    low: Optional[float],
    high: Optional[float],
    direction: str,
) -> str:
    """Determine if a biomarker IMPROVED, WORSENED, or remained STABLE."""
    pct = abs(latest_val - first_val) / max(abs(first_val), 1e-6)
    if pct < 0.02:
        return "STABLE"

    d_first = _distance_from_range(first_val, low, high, direction)
    d_latest = _distance_from_range(latest_val, low, high, direction)

    if d_first == 0.0 and d_latest == 0.0:
        return "STABLE"
    if d_latest < d_first:
        return "IMPROVED"
    if d_latest > d_first:
        return "WORSENED"
    return "STABLE"


def analyze_trends(measurements: List[LabMeasurement]) -> List[BiomarkerTrend]:
    """Group measurements by canonical biomarker and compute ML trend statistics."""
    grouped: Dict[str, List[LabMeasurement]] = {}
    for m in measurements:
        grouped.setdefault(m.canonical_name, []).append(m)

    trends: List[BiomarkerTrend] = []
    for name, items in grouped.items():
        # Sort chronologically and deduplicate same-day readings (keep latest)
        items.sort(key=lambda x: x.report_date)
        dedup: Dict[str, LabMeasurement] = {}
        for it in items:
            dedup[it.report_date.strftime("%Y-%m-%d")] = it
        series = list(dedup.values())

        spec = CATALOG_BY_NAME.get(name)
        direction = spec.direction if spec else "range"
        description = spec.description if spec else ""
        ref_low = series[-1].ref_low if series[-1].ref_low is not None else (spec.default_low if spec else None)
        ref_high = series[-1].ref_high if series[-1].ref_high is not None else (spec.default_high if spec else None)

        first = series[0]
        latest = series[-1]
        abs_change = latest.value - first.value
        pct_change = (abs_change / first.value * 100.0) if abs(first.value) > 1e-9 else 0.0

        slope_per_30d = 0.0
        forecast_60d: Optional[float] = None
        if len(series) >= 2:
            t0 = series[0].report_date
            X = np.array([(s.report_date - t0).days for s in series], dtype=float).reshape(-1, 1)
            y = np.array([s.value for s in series], dtype=float)
            if np.ptp(X) > 0:
                model = LinearRegression()
                model.fit(X, y)
                slope_per_day = float(model.coef_[0])
                slope_per_30d = slope_per_day * 30.0
                future_day = (latest.report_date - t0).days + 60.0
                pred = float(model.predict([[future_day]])[0])
                forecast_60d = max(0.0, pred)
            trend_label = _classify_trend(first.value, latest.value, ref_low, ref_high, direction)
        else:
            trend_label = "SINGLE RECORD"

        trends.append(
            BiomarkerTrend(
                canonical_name=name,
                body_system=latest.body_system,
                unit=latest.unit,
                description=description,
                ref_low=ref_low,
                ref_high=ref_high,
                direction=direction,
                num_points=len(series),
                first_date=first.report_date,
                latest_date=latest.report_date,
                first_value=first.value,
                latest_value=latest.value,
                abs_change=abs_change,
                pct_change=pct_change,
                slope_per_30d=slope_per_30d,
                forecast_60d=forecast_60d,
                latest_status=latest.status,
                trend_label=trend_label,
                history=[(s.report_date, s.value, s.report_name, s.status) for s in series],
            )
        )

    # Sort: out-of-range worsening first, then out-of-range, then borderline, then in-range
    priority = {"OUT OF RANGE": 0, "BORDERLINE": 1, "IN RANGE": 2}
    trend_prio = {"WORSENED": 0, "IMPROVED": 1, "STABLE": 2, "SINGLE RECORD": 3}
    trends.sort(key=lambda t: (priority.get(t.latest_status, 3), trend_prio.get(t.trend_label, 3), t.canonical_name))
    return trends


def summarize_body_systems(trends: List[BiomarkerTrend]) -> List[BodySystemSummary]:
    """Aggregate biomarker trends into SmartReport-style Body System cards."""
    by_sys: Dict[str, List[BiomarkerTrend]] = {}
    for t in trends:
        by_sys.setdefault(t.body_system, []).append(t)

    summaries: List[BodySystemSummary] = []
    for sys_name, items in by_sys.items():
        in_range = sum(1 for i in items if i.latest_status == "IN RANGE")
        borderline = sum(1 for i in items if i.latest_status == "BORDERLINE")
        out_of_range = sum(1 for i in items if i.latest_status == "OUT OF RANGE")
        improved = sum(1 for i in items if i.trend_label == "IMPROVED")
        worsened = sum(1 for i in items if i.trend_label == "WORSENED")
        latest_date = max(i.latest_date for i in items)

        if out_of_range > 0:
            status = "NEEDS ATTENTION"
        elif borderline > 0:
            status = "NEEDS MONITORING"
        else:
            status = "IDEAL HEALTH"

        key_items = [i for i in items if i.latest_status != "IN RANGE"] or items[:3]
        key_markers = [
            f"{i.canonical_name}: {i.latest_value:g} {i.unit} ({i.trend_label})"
            for i in key_items[:3]
        ]

        if status == "IDEAL HEALTH":
            headline = f"{sys_name} markers are within healthy ranges"
            narrative = (
                f"All {in_range} tracked parameter(s) in {sys_name} are currently in range. "
                f"Continue routine monitoring to maintain these steady results."
            )
        elif worsened > 0:
            worsened_names = ", ".join(i.canonical_name for i in items if i.trend_label == "WORSENED")[:120]
            headline = f"Watch worsening trends in {sys_name}"
            narrative = (
                f"{out_of_range} out-of-range and {borderline} borderline marker(s) detected. "
                f"Parameters moving away from the reference range: {worsened_names}. "
                f"Consider discussing these trends with your physician."
            )
        elif improved > 0:
            improved_names = ", ".join(i.canonical_name for i in items if i.trend_label == "IMPROVED")[:120]
            headline = f"{sys_name} showing positive movement"
            narrative = (
                f"{improved} parameter(s) improved ({improved_names}), though "
                f"{out_of_range + borderline} marker(s) still warrant follow-up."
            )
        else:
            headline = f"{sys_name} has markers outside ideal range"
            narrative = (
                f"{out_of_range} out-of-range and {borderline} borderline marker(s) observed "
                f"as of {latest_date.strftime('%d %b %Y')}."
            )

        summaries.append(
            BodySystemSummary(
                body_system=sys_name,
                status=status,
                in_range_count=in_range,
                borderline_count=borderline,
                out_of_range_count=out_of_range,
                improved_count=improved,
                worsened_count=worsened,
                latest_date=latest_date,
                headline=headline,
                narrative=narrative,
                key_markers=key_markers,
            )
        )

    order = {"NEEDS ATTENTION": 0, "NEEDS MONITORING": 1, "IDEAL HEALTH": 2}
    summaries.sort(key=lambda s: (order.get(s.status, 3), s.body_system))
    return summaries


def generate_biomarker_smart_finding(t: BiomarkerTrend) -> str:
    """Generate a tailored, plain-language SmartReport-style finding for a single biomarker."""
    ref_str = ""
    if t.ref_low is not None and t.ref_high is not None:
        ref_str = f"healthy range {t.ref_low:g}-{t.ref_high:g} {t.unit}"
    elif t.ref_high is not None:
        ref_str = f"target <= {t.ref_high:g} {t.unit}"
    elif t.ref_low is not None:
        ref_str = f"target >= {t.ref_low:g} {t.unit}"

    if t.num_points >= 2:
        dir_word = "increased" if t.abs_change > 0 else ("decreased" if t.abs_change < 0 else "remained unchanged")
        change_part = (
            f"{t.canonical_name} {dir_word} from {t.first_value:g} to {t.latest_value:g} {t.unit} "
            f"({t.pct_change:+.1f}%) between {t.first_date.strftime('%d %b %Y')} and {t.latest_date.strftime('%d %b %Y')}."
        )
        if t.trend_label == "IMPROVED":
            status_part = (
                f"This is a positive (improving) trend moving closer to the {ref_str or 'target range'}."
                if ref_str
                else "This is a positive (improving) trend."
            )
            if t.latest_status != "IN RANGE":
                status_part += f" However, the latest value is still {t.latest_status.lower()}, so continued monitoring is advised."
        elif t.trend_label == "WORSENED":
            status_part = (
                f"This trend has worsened and moved further from the {ref_str or 'target range'} "
                f"(currently {t.latest_status}). Prompt discussion with your doctor is recommended."
            )
        else:
            status_part = (
                f"Levels have remained stable and are currently {t.latest_status.lower()}"
                + (f" ({ref_str})." if ref_str else ".")
            )

        proj_part = ""
        if t.forecast_60d is not None and abs(t.slope_per_30d) > 1e-4:
            proj_part = f" At the current pace ({t.slope_per_30d:+.2f} {t.unit}/30d), the 60-day ML projection is ~{t.forecast_60d:.1f} {t.unit}."
        return f"{change_part} {status_part}{proj_part}"
    else:
        base = (
            f"Single reading of {t.latest_value:g} {t.unit} recorded on {t.latest_date.strftime('%d %b %Y')} "
            f"(Status: {t.latest_status}" + (f", {ref_str}" if ref_str else "") + ")."
        )
        if t.latest_status == "OUT OF RANGE":
            advice = " This is outside the reference interval; upload a follow-up report to track its trend and consult your physician."
        elif t.latest_status == "BORDERLINE":
            advice = " This is borderline; retesting on your next check-up will help establish a trend."
        else:
            advice = " Currently within healthy limits. Upload future reports to monitor long-term stability."
        return base + advice


def generate_local_ai_summary(
    trends: List[BiomarkerTrend],
    systems: List[BodySystemSummary],
) -> str:
    """Generate a 100% offline SmartReport-style executive health trend summary."""
    multi = [t for t in trends if t.num_points >= 2]
    worsened = [t for t in multi if t.trend_label == "WORSENED"]
    improved = [t for t in multi if t.trend_label == "IMPROVED"]
    out_of_range = [t for t in trends if t.latest_status == "OUT OF RANGE"]
    attention_sys = [s.body_system for s in systems if s.status == "NEEDS ATTENTION"]

    lines: List[str] = []
    lines.append("### On-Device AI Health Trend Summary")
    lines.append(
        f"Analyzed **{len(trends)} biomarkers** across **{len(systems)} body systems** "
        f"(**{len(multi)}** parameters tracked across multiple dates)."
    )

    if attention_sys:
        lines.append(
            f"- **Priority Body Systems:** {', '.join(attention_sys)} currently need clinical attention."
        )
    if worsened:
        top_w = "; ".join(
            f"**{t.canonical_name}** ({t.first_value:g} → {t.latest_value:g} {t.unit}, {t.pct_change:+.1f}%)"
            for t in worsened[:5]
        )
        lines.append(f"- **Worsening Trends:** {top_w}.")
    if improved:
        top_i = "; ".join(
            f"**{t.canonical_name}** ({t.first_value:g} → {t.latest_value:g} {t.unit}, {t.pct_change:+.1f}%)"
            for t in improved[:5]
        )
        lines.append(f"- **Improving Trends:** {top_i}.")
    if out_of_range and not worsened:
        top_o = "; ".join(
            f"**{t.canonical_name}** ({t.latest_value:g} {t.unit})" for t in out_of_range[:5]
        )
        lines.append(f"- **Out-of-Range Markers:** {top_o}.")

    lines.append(
        "\n*Educational summary generated 100% locally on your device. "
        "Please consult your doctor for personalised medical advice.*"
    )
    return "\n".join(lines)


# --- Cross-Biomarker Clinical Pattern Detection (100% Offline) ---

def detect_clinical_patterns(trends: List[BiomarkerTrend]) -> List[Tuple[str, str]]:
    """Detect multi-biomarker clinical patterns and return (title, explanation) pairs."""
    by_name = {t.canonical_name: t for t in trends}
    patterns: List[Tuple[str, str]] = []

    # 1. Thyroid / Hypothyroid pattern
    tsh = by_name.get("TSH")
    t3 = by_name.get("Total T3")
    t4 = by_name.get("Total T4")
    if tsh and tsh.latest_status != "IN RANGE" and tsh.latest_value > (tsh.ref_high or 5.6):
        extras = []
        if t3 and t3.latest_status != "IN RANGE":
            extras.append(f"Total T3 ({t3.latest_value:g} {t3.unit})")
        if t4 and t4.latest_status != "IN RANGE":
            extras.append(f"Total T4 ({t4.latest_value:g} {t4.unit})")
        detail = f" alongside low {', '.join(extras)}" if extras else ""
        patterns.append((
            "Thyroid Activity Pattern",
            f"Elevated TSH ({tsh.latest_value:g} {tsh.unit}){detail} suggests reduced thyroid activity. "
            "Prompt clinical review of thyroid hormone status and dosage (if on medication) is recommended.",
        ))

    # 2. Red-Cell / Anemia pattern
    hb = by_name.get("Hemoglobin")
    mcv = by_name.get("MCV")
    rdw = by_name.get("RDW-CV")
    if hb and hb.latest_status != "IN RANGE" and hb.latest_value < (hb.ref_low or 12.0):
        clues = [f"Hemoglobin {hb.latest_value:g} {hb.unit}"]
        if mcv and mcv.latest_status != "IN RANGE":
            clues.append(f"MCV {mcv.latest_value:g} {mcv.unit}")
        if rdw and rdw.latest_status != "IN RANGE":
            clues.append(f"RDW-CV {rdw.latest_value:g} {rdw.unit}")
        patterns.append((
            "Red Blood Cell & Iron-Related Pattern",
            f"Combined findings ({', '.join(clues)}) point toward microcytic/anemic red-cell changes. "
            "Discuss iron studies (Ferritin, Serum Iron, TIBC) and B12/Folate correlation with your doctor.",
        ))

    # 3. Mineral Balance pattern (Calcium + Phosphorus)
    ca = by_name.get("Calcium, Serum")
    phos = by_name.get("Phosphorus, Inorganic")
    if (ca and ca.latest_status != "IN RANGE") or (phos and phos.latest_status != "IN RANGE"):
        parts = []
        if ca:
            parts.append(f"Calcium {ca.latest_value:g} {ca.unit} ({ca.trend_label})")
        if phos:
            parts.append(f"Phosphorus {phos.latest_value:g} {phos.unit} ({phos.trend_label})")
        patterns.append((
            "Calcium–Phosphorus Mineral Balance",
            f"{' and '.join(parts)} indicate a mineral imbalance that can relate to Vitamin D, parathyroid hormone (PTH), "
            "or dietary/renal factors. Consider asking your doctor about a repeat panel and PTH check.",
        ))

    # 4. Metabolic / Glycemic & Lipid pattern
    hba1c = by_name.get("HbA1c")
    ldl = by_name.get("LDL Cholesterol")
    hdl = by_name.get("HDL Cholesterol")
    if (hba1c and hba1c.latest_status != "IN RANGE") or (ldl and ldl.latest_status != "IN RANGE") or (hdl and hdl.latest_status != "IN RANGE"):
        parts = []
        if hba1c:
            parts.append(f"HbA1c {hba1c.latest_value:g}% ({hba1c.trend_label})")
        if ldl:
            parts.append(f"LDL {ldl.latest_value:g} {ldl.unit} ({ldl.trend_label})")
        if hdl:
            parts.append(f"HDL {hdl.latest_value:g} {hdl.unit} ({hdl.trend_label})")
        patterns.append((
            "Metabolic & Cardiovascular Profile",
            f"Tracked markers: {', '.join(parts)}. Ongoing tracking of glycemic control and lipid ratios "
            "helps guide diet, aerobic activity, and follow-up testing intervals.",
        ))

    return patterns


def generate_doctor_questions(trends: List[BiomarkerTrend]) -> List[str]:
    """Generate tailored, practical questions for the consumer to ask their physician."""
    questions: List[str] = []
    worsened = [t for t in trends if t.trend_label == "WORSENED"]
    out_of_range = [t for t in trends if t.latest_status == "OUT OF RANGE"]

    if worsened:
        names = ", ".join(t.canonical_name for t in worsened[:3])
        questions.append(
            f"My {names} trended further outside the reference range across recent reports—what could be driving this change and how soon should we retest?"
        )
    if out_of_range:
        top = out_of_range[0]
        questions.append(
            f"Given my latest {top.canonical_name} ({top.latest_value:g} {top.unit}), are any additional confirmatory tests recommended?"
        )
    questions.append(
        "Which dietary, lifestyle, or medication adjustments would have the highest impact before my next blood test?"
    )
    return questions
