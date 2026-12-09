"""100% local PDF & CSV health report parser.

Supports multiple Indian & international diagnostic lab formats (Apollo / Central
Reference Laboratory, Biochemistry Routine multi-line reports, SmartReport summaries,
and CSV uploads). All parsing happens strictly in-memory on the user's device.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import datetime
from typing import BinaryIO, Dict, List, Optional, Tuple, Union

import pandas as pd
from pypdf import PdfReader

from biomarker_catalog import BiomarkerSpec, match_biomarker


@dataclass
class LabMeasurement:
    report_name: str
    report_date: datetime
    patient_name: str
    raw_name: str
    canonical_name: str
    body_system: str
    value: float
    unit: str
    ref_low: Optional[float]
    ref_high: Optional[float]
    ref_text: str
    status: str  # "IN RANGE", "BORDERLINE", "OUT OF RANGE"


DATE_PATTERNS = [
    # 13/Sep/2026, 05/May/2026, 13/Oct/2026
    (r"(?:Collected|Reported|Date|Curated Date)\s*[:\-]?\s*(\d{1,2}[/\-][A-Za-z]{3}[/\-]\d{4})", "%d/%b/%Y"),
    # 05-MAY-2026
    (r"(\d{1,2}-[A-Za-z]{3}-\d{4})", "%d-%b-%Y"),
    # 03-11-2026 or 13/09/2026
    (r"(?:Collected|Reported|Curated Date)\s*[:\-]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})", "%d-%m-%Y"),
    # 2026-09-13
    (r"(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
]


def _extract_pdf_pages(file_bytes: bytes) -> List[str]:
    """Extract text page by page using pypdf (100% local, pure Python)."""
    pages_text: List[str] = []
    reader = PdfReader(io.BytesIO(file_bytes))
    for page in reader.pages:
        txt = page.extract_text() or ""
        if txt.strip():
            pages_text.append(txt)
    return pages_text


def _try_parse_date_str(raw: str) -> Optional[datetime]:
    raw_clean = re.sub(r"\s+", " ", raw.strip()).replace(",", "").replace("/", "-")
    # Handle "06 Dec 2025" -> "06-Dec-2025"
    raw_dash = re.sub(r"\s+", "-", raw_clean)
    for candidate in (raw_dash, raw_clean):
        for fmt in ("%d-%b-%Y", "%d-%B-%Y", "%d-%m-%Y", "%Y-%m-%d", "%b-%d-%Y", "%B-%d-%Y", "%d-%b-%y"):
            try:
                return datetime.strptime(candidate.title(), fmt)
            except ValueError:
                continue
    return None


# Date value token: DD/Mon/YYYY, DD-Mon-YYYY, DD Mon YYYY, DD/MM/YYYY, YYYY-MM-DD, Mon DD, YYYY
_DATE_VAL = (
    r"(\d{1,2}[/\-\s](?:[A-Za-z]{3,9}|\d{1,2})[/\-\s],?\s*\d{2,4}"
    r"|\d{4}[/\-]\d{1,2}[/\-]\d{1,2}"
    r"|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})"
)


def _parse_date_from_text(text: str, filename: str, fallback: Optional[datetime] = None) -> Optional[datetime]:
    """Extract the sample collection date, strictly prioritizing Collected/Sample Date over Reported/Printed."""
    priority_patterns = [
        # Priority 1: Collected / Sample Collection / Drawn date
        rf"(?:Sample\s+|Specimen\s+)?Collect(?:ed|ion)(?:\s+(?:on|date|at|time))?\s*[:\-]?\s*{_DATE_VAL}",
        rf"{_DATE_VAL}\s+(?:\d{{1,2}}:\d{{2}}(?::\d{{2}})?\s*(?:AM|PM)?\s+)?Collect(?:ed|ion)\s+on",
        rf"(?:Sample|Specimen)\s+Date\s*[:\-]?\s*{_DATE_VAL}",
        # Priority 2: Registered / Visit / Received date
        rf"(?:Registered|Reg\.?\s*Date|Visit\s+Date|Receiv(?:ed|ing))(?:\s+(?:on|date))?\s*[:\-]?\s*{_DATE_VAL}",
        # Priority 3: Reported / Curated date
        rf"(?:Reported|Report\s+Date|Curated\s+Date)(?:\s+on)?\s*[:\-]?\s*{_DATE_VAL}",
        # Priority 4: Generic Date label
        rf"\bDate\s*[:\-]\s*{_DATE_VAL}",
        # Priority 5: Any standalone DD-Mon-YYYY / DD/Mon/YYYY / DD Mon YYYY
        r"\b(\d{1,2}[/\-\s][A-Za-z]{3}[/\-\s]\d{4})\b",
    ]

    for pat in priority_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            dt = _try_parse_date_str(m.group(1))
            if dt:
                return dt

    # Try SmartReport ordinal dates like "13th Sep, '26" or "3rd Nov, 2026"
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)\s+([A-Za-z]{3}),?\s*'?(\d{2,4})", text)
    if m:
        day, mon, yr = m.group(1), m.group(2), m.group(3)
        if len(yr) == 2:
            yr = "20" + yr
        dt = _try_parse_date_str(f"{day}-{mon}-{yr}")
        if dt:
            return dt

    if fallback is not None:
        return fallback

    # Fallback: try to infer month/year from filename (e.g. Shuba-May-BT, Shuba-BT-SEP26)
    fn = filename.upper()
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    for idx, mon in enumerate(months, start=1):
        if mon in fn:
            yr_m = re.search(r"(20\d{2}|\d{2})", fn)
            yr = 2026
            if yr_m:
                y = int(yr_m.group(1))
                yr = y if y > 2000 else 2000 + y
            return datetime(yr, idx, 1)

    return datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)


def _parse_patient_name(text: str) -> str:
    m = re.search(
        r"Patient\s*Name\s*[:\-]\s*([A-Za-z.\s]{2,40}?)(?:\s{2,}|Collected|Age|UHID|\n|$)",
        text,
        re.IGNORECASE,
    )
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()
    m2 = re.search(r"Curated for\s*\n\s*([A-Za-z.\s]{2,40})", text, re.IGNORECASE)
    if m2:
        return re.sub(r"\s+", " ", m2.group(1)).strip()
    return "Patient"


def _parse_ref_interval(ref_str: str) -> Tuple[Optional[float], Optional[float]]:
    """Parse reference range strings like '12-15', '< 200', '>=40', '0.34 - 5.60'."""
    if not ref_str:
        return None, None
    s = ref_str.replace(",", "").strip()
    # Range: low - high
    m = re.search(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)", s)
    if m:
        return float(m.group(1)), float(m.group(2))
    # Upper bound: < 200 or <= 5.6
    m = re.search(r"(?:<=|<|≤)\s*(\d+(?:\.\d+)?)", s)
    if m:
        return 0.0, float(m.group(1))
    # Lower bound: > 60 or >= 40
    m = re.search(r"(?:>=|>|≥)\s*(\d+(?:\.\d+)?)", s)
    if m:
        return float(m.group(1)), None
    return None, None


def classify_status(
    value: float,
    low: Optional[float],
    high: Optional[float],
    direction: str = "range",
) -> str:
    """Classify a numeric lab value as IN RANGE, BORDERLINE, or OUT OF RANGE."""
    if low is None and high is None:
        return "IN RANGE"

    if direction == "lower_better" and high is not None:
        if value <= high:
            return "IN RANGE"
        if value <= high * 1.15:
            return "BORDERLINE"
        return "OUT OF RANGE"

    if direction == "higher_better" and low is not None:
        if value >= low:
            return "IN RANGE"
        if value >= low * 0.85:
            return "BORDERLINE"
        return "OUT OF RANGE"

    # Standard two-sided range
    if low is not None and high is not None:
        if low <= value <= high:
            return "IN RANGE"
        span = max(high - low, 1e-6)
        margin = span * 0.12
        if (low - margin) <= value <= (high + margin):
            return "BORDERLINE"
        return "OUT OF RANGE"

    if high is not None:
        return "IN RANGE" if value <= high else "OUT OF RANGE"
    if low is not None:
        return "IN RANGE" if value >= low else "OUT OF RANGE"
    return "IN RANGE"


def _to_float(num_str: str) -> Optional[float]:
    try:
        return float(num_str.replace(",", "").strip())
    except ValueError:
        return None


# Units commonly appearing in blood test reports
UNIT_PATTERN = (
    r"(?:mg/dL|mg/dl|mg%|g/dL|g/dl|gm/dL|gm/dl|gm%|g%|%|fL|Fl|fl|pg/mL|pg/ml|pg|"
    r"ng/mL|ng/ml|ng/dL|ng/dl|ug/dL|ug/dl|μg/dL|µg/dL|"
    r"uIU/mL|μIU/mL|µIU/mL|mIU/L|mIU/mL|IU/mL|IU/ml|IU/L|"
    r"mmol/L|mEq/L|U/L|u/L|"
    r"mm/[1Il]st\s*hr\.?|mm/[1Il]st\s*hour|mm/1\s*hr\.?|mm\s*/\s*hour|mm\s*/\s*hr\.?|mm/h|mm\b|"
    r"cells/cu\.mm|Cells/cu\.mm|cells/cumm|lakhs/cumm|thou/mm3|mill/mm3|"
    r"10\^3/uL|10\^3/ul|10\^6/uL|K/uL|Million/ul|Million/uL|mil/μL|"
    r"mL/min/1\.73m²|mL/min/1\.73m2|ml/min/1\.73\s*m2|mg/L|mg/g|/hpf)"
)


def _extract_measurements_from_lines(
    text: str,
    report_name: str,
    report_date: datetime,
    patient_name: str,
) -> List[LabMeasurement]:
    """Parse both single-line tabular lab rows and multi-line lab blocks."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    found: Dict[str, LabMeasurement] = {}

    # Skip commentary / guideline table sections that contain reference numbers
    in_comment_block = False

    for i, line in enumerate(lines):
        low_line = line.lower()

        if low_line.startswith("comment:") or low_line.startswith("terms and conditions") or low_line.startswith("disclaimer"):
            in_comment_block = True
            continue
        if (
            "test name" in low_line
            or low_line.startswith("parameter")
            or "department of" in low_line
            or "profile" in low_line
            or "hemogram" in low_line
            or "erythrocyte sedimentation" in low_line
            or low_line.startswith("esr")
            or "hba1c" in low_line
            or "glycosylated" in low_line
            or "glycated" in low_line
            or "lipid" in low_line
            or "thyroid" in low_line
            or "vitamin" in low_line
        ):
            in_comment_block = False

        if in_comment_block:
            continue

        # Pattern 1: Single-line tabular row: "<NAME> <VALUE> <UNIT> [<REF>]"
        m_single = re.match(
            rf"^([A-Za-z][A-Za-z0-9\s,./()\[\]:–—\-]{{1,80}}?)\s+(\d[\d,]*(?:\.\d+)?)\s*\*?\s+({UNIT_PATTERN})(?:\s+(.*))?$",
            line,
        )
        if m_single:
            raw_name, val_s, unit, rest = m_single.groups()
            spec = match_biomarker(raw_name, unit)
            val = _to_float(val_s)
            if spec and val is not None:
                ref_low, ref_high = _parse_ref_interval(rest or "")
                low = ref_low if ref_low is not None else spec.default_low
                high = ref_high if ref_high is not None else spec.default_high
                status = classify_status(val, low, high, spec.direction)
                if spec.canonical_name not in found:
                    found[spec.canonical_name] = LabMeasurement(
                        report_name=report_name,
                        report_date=report_date,
                        patient_name=patient_name,
                        raw_name=raw_name.strip(),
                        canonical_name=spec.canonical_name,
                        body_system=spec.body_system,
                        value=val,
                        unit=unit,
                        ref_low=low,
                        ref_high=high,
                        ref_text=(rest or "").strip()[:40],
                        status=status,
                    )
                continue

        # Pattern 2: Single-line ratio row without unit (e.g. "CHOL / HDL RATIO 4.30 0-4.97 Calculated")
        m_ratio = re.match(
            r"^([A-Za-z][A-Za-z0-9\s/()\-]{3,45}?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?)",
            line,
        )
        if m_ratio:
            raw_name, val_s, ref_s = m_ratio.groups()
            spec = match_biomarker(raw_name, "")
            val = _to_float(val_s)
            if spec and val is not None and spec.canonical_name not in found:
                ref_low, ref_high = _parse_ref_interval(ref_s)
                low = ref_low if ref_low is not None else spec.default_low
                high = ref_high if ref_high is not None else spec.default_high
                found[spec.canonical_name] = LabMeasurement(
                    report_name=report_name,
                    report_date=report_date,
                    patient_name=patient_name,
                    raw_name=raw_name.strip(),
                    canonical_name=spec.canonical_name,
                    body_system=spec.body_system,
                    value=val,
                    unit=spec.default_unit,
                    ref_low=low,
                    ref_high=high,
                    ref_text=ref_s.strip(),
                    status=classify_status(val, low, high, spec.direction),
                )
                continue

        # Pattern 3: Multi-line block (e.g. SHUBA-BT.pdf):
        # Line i: "Calcium" or "*Vitamin B12" or "Glycosylated Hemoglobin- HbA1C"
        # Line i+1..i+3: "(Method: ...)" / "Sample Type : ..."
        # Line i+1..i+4: "6.0 mg/dL 8.8 - 10.6"
        clean_header = line.lstrip("*•. ").strip()
        if "whole blood" in low_line or "profile" in low_line:
            continue
        spec = match_biomarker(clean_header, "")
        if spec and spec.canonical_name not in found:
            # Look ahead up to 4 lines for a value + unit line
            for offset in range(1, 5):
                if i + offset >= len(lines):
                    break
                nxt = lines[i + offset]
                m_val = re.match(
                    rf"^(\d[\d,]*(?:\.\d+)?)\s*\*?\s+({UNIT_PATTERN})(?:\s+(.*))?$",
                    nxt,
                )
                if m_val:
                    val_s, unit, rest = m_val.groups()
                    # Re-check spec with unit (important for WBC % vs absolute)
                    spec_u = match_biomarker(clean_header, unit)
                    val = _to_float(val_s)
                    if spec_u and val is not None and spec_u.canonical_name not in found:
                        ref_low, ref_high = _parse_ref_interval(rest or "")
                        low = ref_low if ref_low is not None else spec_u.default_low
                        high = ref_high if ref_high is not None else spec_u.default_high
                        found[spec_u.canonical_name] = LabMeasurement(
                            report_name=report_name,
                            report_date=report_date,
                            patient_name=patient_name,
                            raw_name=clean_header,
                            canonical_name=spec_u.canonical_name,
                            body_system=spec_u.body_system,
                            value=val,
                            unit=unit,
                            ref_low=low,
                            ref_high=high,
                            ref_text=(rest or "").strip()[:40],
                            status=classify_status(val, low, high, spec_u.direction),
                        )
                    break
                # Also handle standalone numeric line followed by unit on the next line
                m_num_only = re.match(r"^(\d[\d,]*(?:\.\d+)?)\s*\*?$", nxt)
                if m_num_only:
                    val = _to_float(m_num_only.group(1))
                    next_unit = ""
                    next_ref = ""
                    if i + offset + 1 < len(lines):
                        u_m = re.match(rf"^({UNIT_PATTERN})(?:\s+(.*))?$", lines[i + offset + 1])
                        if u_m:
                            next_unit = u_m.group(1)
                            next_ref = (u_m.group(2) or "").strip()
                        else:
                            next_ref = lines[i + offset + 1]
                    spec_u = match_biomarker(clean_header, next_unit)
                    if spec_u and val is not None and spec_u.canonical_name not in found:
                        ref_low, ref_high = _parse_ref_interval(next_ref)
                        low = ref_low if ref_low is not None else spec_u.default_low
                        high = ref_high if ref_high is not None else spec_u.default_high
                        found[spec_u.canonical_name] = LabMeasurement(
                            report_name=report_name,
                            report_date=report_date,
                            patient_name=patient_name,
                            raw_name=clean_header,
                            canonical_name=spec_u.canonical_name,
                            body_system=spec_u.body_system,
                            value=val,
                            unit=next_unit or spec_u.default_unit,
                            ref_low=low,
                            ref_high=high,
                            ref_text=next_ref[:40],
                            status=classify_status(val, low, high, spec_u.direction),
                        )
                    break
                # Stop looking ahead if we hit another biomarker line
                if match_biomarker(nxt.lstrip("*•. ").strip(), "") is not None:
                    break

        # Pattern 4: Reversed Central Reference Lab format (e.g. "ng/mL 3.5-77 80.6 * THYROGLOBULIN - SERUM")
        m_rev = re.match(
            rf"^({UNIT_PATTERN})\s+([\d.\-<>=]+)\s+(\d[\d,]*(?:\.\d+)?)\s*\*?\s+([A-Za-z][A-Za-z0-9\s\-()/]+)$",
            line,
        )
        if m_rev:
            unit, ref_s, val_s, raw_name = m_rev.groups()
            spec = match_biomarker(raw_name, unit)
            val = _to_float(val_s)
            if spec and val is not None and spec.canonical_name not in found:
                ref_low, ref_high = _parse_ref_interval(ref_s)
                low = ref_low if ref_low is not None else spec.default_low
                high = ref_high if ref_high is not None else spec.default_high
                found[spec.canonical_name] = LabMeasurement(
                    report_name=report_name,
                    report_date=report_date,
                    patient_name=patient_name,
                    raw_name=raw_name.strip(),
                    canonical_name=spec.canonical_name,
                    body_system=spec.body_system,
                    value=val,
                    unit=unit,
                    ref_low=low,
                    ref_high=high,
                    ref_text=ref_s.strip(),
                    status=classify_status(val, low, high, spec.direction),
                )
                continue

        # Pattern 5: "<NAME> <VALUE> [<REF>] [<UNIT>]" (handles labs where Unit follows Ref Range or is omitted)
        m_val_only = re.match(
            r"^([A-Za-z][A-Za-z0-9\s,./()\[\]:–—\-]{1,80}?)\s+(\d[\d,]*(?:\.\d+)?)\s*\*?(?:\s+(.*))?$",
            line,
        )
        if m_val_only:
            raw_name, val_s, rest = m_val_only.groups()
            rest = (rest or "").strip()
            # Avoid matching prose sentences or dates
            if len(rest) <= 55 and not re.match(r"^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b", rest, re.I):
                unit_m = re.search(rf"({UNIT_PATTERN})", rest)
                unit = unit_m.group(1) if unit_m else ""
                spec = match_biomarker(raw_name, unit)
                val = _to_float(val_s)
                if spec and val is not None and spec.canonical_name not in found:
                    ref_low, ref_high = _parse_ref_interval(rest)
                    # Only accept if rest is empty, has a unit, or has a reference range
                    if not rest or unit or ref_low is not None or ref_high is not None:
                        low = ref_low if ref_low is not None else spec.default_low
                        high = ref_high if ref_high is not None else spec.default_high
                        found[spec.canonical_name] = LabMeasurement(
                            report_name=report_name,
                            report_date=report_date,
                            patient_name=patient_name,
                            raw_name=raw_name.strip(),
                            canonical_name=spec.canonical_name,
                            body_system=spec.body_system,
                            value=val,
                            unit=unit or spec.default_unit,
                            ref_low=low,
                            ref_high=high,
                            ref_text=rest[:40],
                            status=classify_status(val, low, high, spec.direction),
                        )

    return list(found.values())


def parse_pdf_report(file_bytes: bytes, filename: str) -> List[LabMeasurement]:
    """Parse a single PDF health report page-by-page so each attribute keeps its exact collection date."""
    pages = _extract_pdf_pages(file_bytes)
    full_text = "\n\n".join(pages)
    doc_date = _parse_date_from_text(full_text, filename) or datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
    patient_name = _parse_patient_name(full_text)

    by_key: Dict[Tuple[str, str], LabMeasurement] = {}
    for page_text in pages:
        page_date = _parse_date_from_text(page_text, filename, fallback=doc_date) or doc_date
        page_items = _extract_measurements_from_lines(page_text, filename, page_date, patient_name)
        for item in page_items:
            key = (item.canonical_name, item.report_date.strftime("%Y-%m-%d"))
            if key not in by_key:
                by_key[key] = item

    return list(by_key.values())


def parse_csv_report(file_bytes: bytes, filename: str) -> List[LabMeasurement]:
    """Parse a CSV health record with columns like date, parameter/test, value, unit."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    cols = {c.lower().strip(): c for c in df.columns}

    name_col = next((cols[k] for k in ("parameter", "test", "test_name", "biomarker", "name") if k in cols), None)
    val_col = next((cols[k] for k in ("value", "result", "reading") if k in cols), None)
    date_col = next((cols[k] for k in ("date", "report_date", "collected") if k in cols), None)
    unit_col = next((cols[k] for k in ("unit", "units") if k in cols), None)

    if not name_col or not val_col:
        return []

    measurements: List[LabMeasurement] = []
    for _, row in df.iterrows():
        raw_name = str(row[name_col])
        val = _to_float(str(row[val_col]))
        if val is None:
            continue
        unit = str(row[unit_col]) if unit_col and pd.notna(row[unit_col]) else ""
        spec = match_biomarker(raw_name, unit)
        if not spec:
            continue
        dt = pd.to_datetime(row[date_col]).to_pydatetime() if date_col and pd.notna(row[date_col]) else datetime.today()
        measurements.append(
            LabMeasurement(
                report_name=filename,
                report_date=dt,
                patient_name="Patient",
                raw_name=raw_name,
                canonical_name=spec.canonical_name,
                body_system=spec.body_system,
                value=val,
                unit=unit or spec.default_unit,
                ref_low=spec.default_low,
                ref_high=spec.default_high,
                ref_text="",
                status=classify_status(val, spec.default_low, spec.default_high, spec.direction),
            )
        )
    return measurements
