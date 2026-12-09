"""Generate anonymized demo blood test PDF reports (zero real patient PII)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from fpdf import FPDF


def _write_demo_pdf(
    out_path: Path,
    collected_date: str,
    report_title: str,
    sections: List[Tuple[str, List[Tuple[str, str, str, str]]]],
) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_fill_color(234, 88, 12)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(pdf.epw, 11, f"DEMO DIAGNOSTICS LAB - {report_title}", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Anonymized metadata (no real patient details)
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(pdf.epw, 5.5, "Patient Name : Demo Patient", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(pdf.epw, 5.5, f"Collected : {collected_date}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(pdf.epw, 5.5, "Status : Final Demo Report (Anonymized)", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    for sec_title, rows in sections:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(194, 65, 12)
        pdf.cell(pdf.epw, 7, sec_title, new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(60, 60, 60)
        pdf.cell(pdf.epw, 5.5, "Test Name    Result    Unit    Bio. Ref. Interval", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(25, 25, 25)
        for name, val, unit, ref in rows:
            line = f"{name}  {val}  {unit}  {ref}"
            pdf.cell(pdf.epw, 5.5, line, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))


def main() -> None:
    out_dir = Path(__file__).parent / "sample_reports"

    # 1. May 2026 Demo Report
    _write_demo_pdf(
        out_dir / "Demo_Report_May2026.pdf",
        collected_date="05/May/2026 08:00AM",
        report_title="HEMATOLOGY & THYROID PANEL",
        sections=[
            (
                "HEMOGRAM",
                [
                    ("HAEMOGLOBIN", "9.8", "gm%", "12-15"),
                    ("PCV", "36.40", "%", "40-50"),
                    ("RBC COUNT", "5.01", "Million/ul", "4.5-5.5"),
                    ("MCV", "72.7", "fL", "83-101"),
                    ("MCH", "19.6", "pg", "27-32"),
                    ("MCHC", "26.9", "g/dL", "31.5-34.5"),
                    ("RDW-CV", "21.2", "%", "11.6-14"),
                    ("TOTAL LEUCOCYTE COUNT (TLC)", "10,890", "cells/cu.mm", "4000-10000"),
                    ("NEUTROPHILS", "76.2", "%", "40-80"),
                    ("LYMPHOCYTES", "18.1", "%", "20-40"),
                    ("EOSINOPHILS", "1.6", "%", "1-6"),
                    ("MONOCYTES", "3.8", "%", "2-10"),
                    ("BASOPHILS", "0.3", "%", "0-2"),
                    ("PLATELET COUNT", "382000", "cells/cu.mm", "150000-410000"),
                    ("ESR", "65", "mm/hour", "0-20"),
                ],
            ),
            (
                "THYROID PANEL",
                [
                    ("TRI-IODOTHYRONINE (T3, TOTAL)", "33.3", "ng/dL", "84.6-202"),
                    ("THYROXINE (T4, TOTAL)", "1.2", "ug/dL", "5.12-14.06"),
                    ("TSH", "124.00", "uIU/mL", "0.27-4.20"),
                    ("FREE T3 (FT3)", "0.83", "pg/mL", "2.42-4.36"),
                    ("FREE T4 (FT4)", "0.10", "ng/dL", "0.8-1.68"),
                ],
            ),
        ],
    )

    # 2. Sep 2026 Demo Report
    _write_demo_pdf(
        out_dir / "Demo_Report_Sep2026.pdf",
        collected_date="13/Sep/2026 10:30AM",
        report_title="ANNUAL HEALTH CHECK-UP",
        sections=[
            (
                "HEMOGRAM",
                [
                    ("HAEMOGLOBIN", "10.5", "gm%", "12-15"),
                    ("PCV", "38.60", "%", "40-50"),
                    ("RBC COUNT", "5.02", "Million/ul", "4.5-5.5"),
                    ("MCV", "76.9", "fL", "83-101"),
                    ("MCH", "20.9", "pg", "27-32"),
                    ("MCHC", "27.2", "g/dL", "31.5-34.5"),
                    ("RDW-CV", "19.9", "%", "11.6-14"),
                    ("TOTAL LEUCOCYTE COUNT (TLC)", "9,250", "cells/cu.mm", "4000-10000"),
                    ("NEUTROPHILS", "72.1", "%", "40-80"),
                    ("LYMPHOCYTES", "19.6", "%", "20-40"),
                    ("PLATELET COUNT", "364000", "cells/cu.mm", "150000-410000"),
                    ("ESR", "54", "mm/hour", "0-20"),
                ],
            ),
            (
                "GLUCOSE & LIPIDS",
                [
                    ("GLUCOSE, FASTING", "90", "mg/dL", "70-100"),
                    ("HBA1C", "6.4", "%", "4.0-5.6"),
                    ("ESTIMATED AVERAGE GLUCOSE (eAG)", "137", "mg/dL", "70-117"),
                    ("TOTAL CHOLESTEROL", "231", "mg/dL", "< 200"),
                    ("TRIGLYCERIDES", "165", "mg/dL", "< 150"),
                    ("HDL CHOLESTEROL", "54", "mg/dL", ">= 50"),
                    ("NON-HDL CHOLESTEROL", "177", "mg/dL", "< 130"),
                    ("LDL CHOLESTEROL", "143.8", "mg/dL", "< 100"),
                    ("VLDL CHOLESTEROL", "33", "mg/dL", "< 30"),
                ],
            ),
            (
                "LIVER, KIDNEY & THYROID",
                [
                    ("BILIRUBIN, TOTAL", "0.16", "mg/dL", "0-1.2"),
                    ("ALT (SGPT)", "16", "U/L", "10-35"),
                    ("AST (SGOT)", "24.0", "U/L", "10-50"),
                    ("ALBUMIN", "4.09", "g/dL", "3.5-5.2"),
                    ("CREATININE", "0.80", "mg/dL", "0.5-0.9"),
                    ("eGFR", "95.00", "mL/min/1.73m2", "> 60"),
                    ("UREA", "21.00", "mg/dL", "13-43"),
                    ("CALCIUM", "8.90", "mg/dL", "8.6-10.2"),
                    ("PHOSPHORUS, INORGANIC", "4.60", "mg/dL", "2.5-4.5"),
                    ("SODIUM", "142", "mmol/L", "136-145"),
                    ("POTASSIUM", "4.4", "mmol/L", "3.5-5.1"),
                    ("TRI-IODOTHYRONINE (T3, TOTAL)", "19.5", "ng/dL", "87-178"),
                    ("THYROXINE (T4, TOTAL)", "0.82", "ug/dL", "5.48-14.28"),
                    ("TSH", "140.00", "uIU/mL", "0.34-5.60"),
                ],
            ),
        ],
    )

    # 3. Oct 2026 Demo Report
    _write_demo_pdf(
        out_dir / "Demo_Report_Oct2026.pdf",
        collected_date="13/Oct/2026 10:15AM",
        report_title="FOLLOW-UP BIOCHEMISTRY & VITAMINS",
        sections=[
            (
                "GLUCOSE & LIPIDS",
                [
                    ("HBA1C", "6.2", "%", "4.0-5.6"),
                    ("ESTIMATED AVERAGE GLUCOSE (eAG)", "131", "mg/dL", "70-117"),
                    ("TOTAL CHOLESTEROL", "116", "mg/dL", "< 200"),
                    ("TRIGLYCERIDES", "77", "mg/dL", "< 150"),
                    ("HDL CHOLESTEROL", "37", "mg/dL", ">= 50"),
                    ("NON-HDL CHOLESTEROL", "79", "mg/dL", "< 130"),
                    ("LDL CHOLESTEROL", "76", "mg/dL", "< 100"),
                    ("VLDL CHOLESTEROL", "3", "mg/dL", "< 30"),
                ],
            ),
            (
                "KIDNEY, MINERALS & VITAMINS",
                [
                    ("UREA", "16", "mg/dL", "15-45"),
                    ("CREATININE", "0.5", "mg/dL", "0.5-1.2"),
                    ("URIC ACID", "3.7", "mg/dL", "3.5-7.2"),
                    ("CALCIUM", "6.0", "mg/dL", "8.8-10.6"),
                    ("PHOSPHORUS, INORGANIC", "5.7", "mg/dL", "2.5-4.5"),
                    ("SODIUM", "139", "mmol/L", "135-145"),
                    ("POTASSIUM", "4.55", "mmol/L", "3.5-5.0"),
                    ("CHLORIDE", "101.1", "mmol/L", "98-107"),
                    ("VITAMIN B12", "706", "pg/mL", "211-911"),
                    ("VITAMIN D TOTAL", "30.8", "ng/mL", "30-100"),
                ],
            ),
        ],
    )
    print(f"Created 3 anonymized demo reports in {out_dir}")


if __name__ == "__main__":
    main()
