# Health Records Comparator & Trend Analyzer

A privacy-first health records comparator that parses multiple blood test reports (PDF / CSV), tracks how every biomarker changes over time, generates plain-language **Smart Findings** and **Body System** overviews, and exports downloadable PDF reports with embedded trend graphs.

> **Privacy First:** Your health records are processed locally in memory and never sent to any external AI or cloud API.

---

## Two Ways to Use This App

This repository provides **two versions** of the app so you can choose what fits your device best:

### 1. Offline Mobile & Desktop PWA (`docs/` — Works in Airplane Mode)
- **Live URL (GitHub Pages):** [https://ganeshkumar-chandrasekaran.github.io/health-records-trend-analyzer/](https://ganeshkumar-chandrasekaran.github.io/health-records-trend-analyzer/)
- **How it works:** 100% client-side HTML/JS Progressive Web App using bundled `PDF.js` and a Service Worker (`docs/sw.js`).
- **True Airplane-Mode Support:** Open the link once while online (or tap **Add to Home Screen** on iOS/Android). After that, it works **completely offline even in Airplane Mode**—PDF parsing, trend graphs, Smart Findings, CSV export, and Print/Save-as-PDF all run directly on your phone or browser.

### 2. Streamlit Web App (`app.py` — Desktop Local or Streamlit Cloud)
- **How it works:** Python Streamlit dashboard with interactive Plotly trend charts, optional 60-day trend projection, clickable Body System overview tables, and one-click **Smart Health Trend Report PDF** download with embedded graphs.
- **Run 100% Offline Locally:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  streamlit run app.py
  ```
  Then open `http://localhost:8501` in your browser.
- **Deploy on Streamlit Community Cloud:** Point [share.streamlit.io](https://share.streamlit.io) to this repository (`main` branch, `app.py`).

---

## Key Features

- **Multi-Report Longitudinal Trends:** Upload 2 or more blood test PDFs/CSVs to compare values chronologically across dates.
- **Cross-Lab Biomarker Normalization:** Automatically aligns naming differences across labs (e.g., `HbA1c (Glycosylated Haemoglobin)` vs `HBA1C`, `Erythrocyte sedimentation Rate - ESR` / `mm/Ist hr.`, `Mean Blood Glucose` vs `eAG`, `Mean Corpuscular Haemoglobin` vs `MCH`, etc.).
- **Smart Health Overview:** Groups biomarkers into Body Systems (`Blood Health`, `Heart Health`, `Hormone Health`, `Blood Glucose`, `Kidney Health`, `Bone & Muscle`, `Vitamins`, `GI & Liver Health`) with `IDEAL HEALTH`, `NEEDS MONITORING`, and `NEEDS ATTENTION` status badges, Previous vs. Latest tables, and interactive row-selectable mini trend graphs.
- **Per-Attribute Smart Findings:** Explains how each biomarker changed, whether it `IMPROVED`, `WORSENED`, or remained `STABLE` relative to its reference range, and highlights cross-biomarker clinical patterns.
- **PDF & CSV Export:** Download a full Smart Health Trend Report PDF (with embedded trend graphs and auto-wrapped Body System tables) or export the side-by-side comparison matrix as CSV.
- **Anonymized Demo Reports:** Includes 3 anonymized sample PDFs in `sample_reports/` (zero real patient details) so you can explore the app immediately.

---

## Project Structure

```text
.
├── app.py                     # Streamlit web application
├── biomarker_catalog.py       # Canonical biomarker catalog & cross-lab synonyms
├── pdf_parser.py              # Local page-by-page PDF & CSV lab report parser
├── trend_ai.py                # On-device trend analysis, Smart Findings & pattern detection
├── pdf_export.py              # Local PDF report generator with embedded trend graphs
├── generate_demo_reports.py   # Script to generate anonymized demo PDFs
├── sample_reports/            # Anonymized demo blood test PDFs
├── .streamlit/config.toml     # Orange theme & minimal toolbar configuration
├── requirements.txt           # Python dependencies for Streamlit app
└── docs/                      # 100% offline client-side Mobile PWA (GitHub Pages)
    ├── index.html
    ├── app.js
    ├── manifest.json
    ├── sw.js
    └── vendor/                # Bundled PDF.js for zero-CDN offline use
```

---

## Disclaimer

This tool is for **educational and informational purposes only** and is not a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified physician regarding your lab results.
