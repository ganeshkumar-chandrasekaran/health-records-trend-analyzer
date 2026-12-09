"""Canonical biomarker catalog for normalizing lab test names across different labs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class BiomarkerSpec:
    canonical_name: str
    body_system: str
    default_unit: str
    default_low: Optional[float]
    default_high: Optional[float]
    # "range" = inside [low, high] is best
    # "lower_better" = <= high is best (e.g., LDL, Triglycerides, HbA1c, ESR)
    # "higher_better" = >= low is best (e.g., HDL, eGFR)
    direction: str
    aliases: Tuple[str, ...]
    description: str


BIOMARKER_CATALOG: List[BiomarkerSpec] = [
    # --- Blood Health (CBC / Hemogram) ---
    BiomarkerSpec(
        canonical_name="Hemoglobin",
        body_system="Blood Health",
        default_unit="g/dL",
        default_low=12.0,
        default_high=15.0,
        direction="range",
        aliases=("haemoglobin", "hemoglobin", "hb"),
        description="Oxygen-carrying protein in red blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Packed Cell Volume (PCV)",
        body_system="Blood Health",
        default_unit="%",
        default_low=36.0,
        default_high=46.0,
        direction="range",
        aliases=("pcv", "packed cell volume", "hematocrit", "haematocrit", "hct"),
        description="Percentage of blood volume made up of red blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="RBC Count",
        body_system="Blood Health",
        default_unit="Million/uL",
        default_low=4.0,
        default_high=5.5,
        direction="range",
        aliases=("rbc count", "red blood cell count", "erythrocytes"),
        description="Total number of red blood cells per microliter of blood.",
    ),
    BiomarkerSpec(
        canonical_name="MCV",
        body_system="Blood Health",
        default_unit="fL",
        default_low=83.0,
        default_high=101.0,
        direction="range",
        aliases=("mcv", "mean cell volume", "mean corpuscular volume"),
        description="Average size of red blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="MCH",
        body_system="Blood Health",
        default_unit="pg",
        default_low=27.0,
        default_high=32.0,
        direction="range",
        aliases=("mch", "mean corpuscular hb", "mean corpuscular hemoglobin"),
        description="Average amount of hemoglobin per red blood cell.",
    ),
    BiomarkerSpec(
        canonical_name="MCHC",
        body_system="Blood Health",
        default_unit="g/dL",
        default_low=31.5,
        default_high=34.5,
        direction="range",
        aliases=("mchc", "mean corpuscular hb concentration"),
        description="Average concentration of hemoglobin inside red blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="RDW-CV",
        body_system="Blood Health",
        default_unit="%",
        default_low=11.6,
        default_high=14.0,
        direction="range",
        aliases=("rdw-cv", "r.d.w", "rdw", "red cell distribution width"),
        description="Variation in red blood cell size.",
    ),
    BiomarkerSpec(
        canonical_name="Total WBC Count",
        body_system="Blood Health",
        default_unit="cells/cu.mm",
        default_low=4000.0,
        default_high=10000.0,
        direction="range",
        aliases=(
            "total leucocyte count",
            "total leucocytes count",
            "total leukocyte count",
            "tlc",
            "wbc count",
            "wbc",
        ),
        description="White blood cells that defend against infection.",
    ),
    BiomarkerSpec(
        canonical_name="Neutrophils (%)",
        body_system="Blood Health",
        default_unit="%",
        default_low=40.0,
        default_high=80.0,
        direction="range",
        aliases=("neutrophils",),
        description="Percentage of neutrophils among white blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Lymphocytes (%)",
        body_system="Blood Health",
        default_unit="%",
        default_low=20.0,
        default_high=40.0,
        direction="range",
        aliases=("lymphocytes",),
        description="Percentage of lymphocytes among white blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Eosinophils (%)",
        body_system="Blood Health",
        default_unit="%",
        default_low=1.0,
        default_high=6.0,
        direction="range",
        aliases=("eosinophils",),
        description="Percentage of eosinophils among white blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Monocytes (%)",
        body_system="Blood Health",
        default_unit="%",
        default_low=2.0,
        default_high=10.0,
        direction="range",
        aliases=("monocytes",),
        description="Percentage of monocytes among white blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Basophils (%)",
        body_system="Blood Health",
        default_unit="%",
        default_low=0.0,
        default_high=2.0,
        direction="range",
        aliases=("basophils",),
        description="Percentage of basophils among white blood cells.",
    ),
    BiomarkerSpec(
        canonical_name="Platelet Count",
        body_system="Blood Health",
        default_unit="cells/cu.mm",
        default_low=150000.0,
        default_high=410000.0,
        direction="range",
        aliases=("platelet count", "platelets", "plt"),
        description="Blood cells responsible for clotting.",
    ),
    BiomarkerSpec(
        canonical_name="MPV",
        body_system="Blood Health",
        default_unit="fL",
        default_low=8.1,
        default_high=13.9,
        direction="range",
        aliases=("mpv", "mean platelet volume"),
        description="Average size of platelets.",
    ),
    BiomarkerSpec(
        canonical_name="ESR",
        body_system="Blood Health",
        default_unit="mm/hour",
        default_low=0.0,
        default_high=20.0,
        direction="lower_better",
        aliases=("esr", "e.s.r", "erythrocyte sedimentation rate", "sedimentation rate"),
        description="Non-specific marker of inflammation in the body.",
    ),
    # --- Blood Glucose ---
    BiomarkerSpec(
        canonical_name="HbA1c",
        body_system="Blood Glucose",
        default_unit="%",
        default_low=4.0,
        default_high=5.6,
        direction="lower_better",
        aliases=(
            "hba1c",
            "glycated hemoglobin",
            "glycosylated hemoglobin",
            "glycated haemoglobin",
            "glycosylated haemoglobin",
        ),
        description="Average blood sugar control over the past 2–3 months.",
    ),
    BiomarkerSpec(
        canonical_name="Estimated Average Glucose (eAG)",
        body_system="Blood Glucose",
        default_unit="mg/dL",
        default_low=70.0,
        default_high=117.0,
        direction="lower_better",
        aliases=("estimated average glucose", "eag"),
        description="Translates HbA1c into an estimated daily blood glucose average.",
    ),
    BiomarkerSpec(
        canonical_name="Fasting Glucose",
        body_system="Blood Glucose",
        default_unit="mg/dL",
        default_low=70.0,
        default_high=100.0,
        direction="range",
        aliases=(
            "glucose, fasting",
            "glucose - fasting",
            "glucose (fasting)",
            "glucose fasting",
            "fasting glucose",
            "fasting blood sugar",
            "fasting blood glucose",
            "fasting plasma glucose",
            "fbs",
            "fpg",
        ),
        description="Blood sugar level after an overnight fast.",
    ),
    BiomarkerSpec(
        canonical_name="Oral Glucose Challenge (OGCT)",
        body_system="Blood Glucose",
        default_unit="mg/dL",
        default_low=70.0,
        default_high=140.0,
        direction="lower_better",
        aliases=("oral glucose challenge", "ogct", "post prandial glucose"),
        description="Blood sugar level measured after a glucose challenge.",
    ),
    # --- Heart Health (Lipid Profile) ---
    BiomarkerSpec(
        canonical_name="Total Cholesterol",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=200.0,
        direction="lower_better",
        aliases=("total cholesterol", "cholesterol, total", "cholesterol - total", "serum cholesterol"),
        description="Combined measure of good and bad cholesterol in the blood.",
    ),
    BiomarkerSpec(
        canonical_name="Triglycerides",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=150.0,
        direction="lower_better",
        aliases=("triglycerides", "tg"),
        description="Type of fat in the blood associated with cardiovascular risk.",
    ),
    BiomarkerSpec(
        canonical_name="HDL Cholesterol",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=50.0,
        default_high=100.0,
        direction="higher_better",
        aliases=("hdl cholesterol", "hdl-cholesterol", "cholesterol - hdl", "hdl-c"),
        description="Protective 'good' cholesterol that helps clear excess lipids.",
    ),
    BiomarkerSpec(
        canonical_name="Non-HDL Cholesterol",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=130.0,
        direction="lower_better",
        aliases=("non-hdl cholesterol", "non hdl cholesterol"),
        description="All atherogenic cholesterol particles (Total minus HDL).",
    ),
    BiomarkerSpec(
        canonical_name="LDL Cholesterol",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=100.0,
        direction="lower_better",
        aliases=("ldl cholesterol", "ldl-cholesterol", "cholesterol - ldl", "ldl-c"),
        description="'Bad' cholesterol that can build up in artery walls.",
    ),
    BiomarkerSpec(
        canonical_name="VLDL Cholesterol",
        body_system="Heart Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=30.0,
        direction="lower_better",
        aliases=("vldl cholesterol", "vldl"),
        description="Very low-density lipoprotein linked closely to triglycerides.",
    ),
    BiomarkerSpec(
        canonical_name="Total Cholesterol / HDL Ratio",
        body_system="Heart Health",
        default_unit="ratio",
        default_low=0.0,
        default_high=4.97,
        direction="lower_better",
        aliases=("chol / hdl ratio", "total cholesterol / hdl ratio", "tc/hdl"),
        description="Ratio of total cholesterol to protective HDL cholesterol.",
    ),
    # --- Hormone Health (Thyroid) ---
    BiomarkerSpec(
        canonical_name="TSH",
        body_system="Hormone Health",
        default_unit="uIU/mL",
        default_low=0.34,
        default_high=5.60,
        direction="range",
        aliases=(
            "tsh",
            "thyroid stimulating hormone",
        ),
        description="Pituitary hormone regulating thyroid gland activity.",
    ),
    BiomarkerSpec(
        canonical_name="Total T3",
        body_system="Hormone Health",
        default_unit="ng/dL",
        default_low=87.0,
        default_high=178.0,
        direction="range",
        aliases=("tri-iodothyronine", "t3, total", "total t3"),
        description="Active thyroid hormone regulating metabolism.",
    ),
    BiomarkerSpec(
        canonical_name="Total T4",
        body_system="Hormone Health",
        default_unit="ug/dL",
        default_low=5.48,
        default_high=14.28,
        direction="range",
        aliases=("thyroxine", "t4, total", "total t4"),
        description="Primary hormone produced by the thyroid gland.",
    ),
    BiomarkerSpec(
        canonical_name="Free T3 (FT3)",
        body_system="Hormone Health",
        default_unit="pg/mL",
        default_low=2.42,
        default_high=4.36,
        direction="range",
        aliases=("free t3", "ft3"),
        description="Unbound, biologically active T3 thyroid hormone.",
    ),
    BiomarkerSpec(
        canonical_name="Free T4 (FT4)",
        body_system="Hormone Health",
        default_unit="ng/dL",
        default_low=0.80,
        default_high=1.68,
        direction="range",
        aliases=("free t4", "ft4"),
        description="Unbound, biologically active T4 thyroid hormone.",
    ),
    BiomarkerSpec(
        canonical_name="Thyroglobulin",
        body_system="Hormone Health",
        default_unit="ng/mL",
        default_low=3.5,
        default_high=77.0,
        direction="range",
        aliases=("thyroglobulin",),
        description="Protein produced by thyroid tissue.",
    ),
    BiomarkerSpec(
        canonical_name="Anti-Thyroglobulin Antibody",
        body_system="Hormone Health",
        default_unit="IU/mL",
        default_low=0.0,
        default_high=4.11,
        direction="lower_better",
        aliases=("anti-thyroglobulin", "anti thyroglobulin"),
        description="Antibodies against thyroglobulin; elevated in autoimmune thyroiditis.",
    ),
    # --- Kidney Health & Minerals ---
    BiomarkerSpec(
        canonical_name="Creatinine",
        body_system="Kidney Health",
        default_unit="mg/dL",
        default_low=0.5,
        default_high=1.1,
        direction="range",
        aliases=("creatinine",),
        description="Waste product filtered by the kidneys.",
    ),
    BiomarkerSpec(
        canonical_name="eGFR",
        body_system="Kidney Health",
        default_unit="mL/min/1.73m2",
        default_low=60.0,
        default_high=150.0,
        direction="higher_better",
        aliases=("egfr", "estimated glomerular filtration rate"),
        description="Estimated kidney filtration rate.",
    ),
    BiomarkerSpec(
        canonical_name="Urea",
        body_system="Kidney Health",
        default_unit="mg/dL",
        default_low=13.0,
        default_high=43.0,
        direction="range",
        aliases=("urea",),
        description="Nitrogen waste product cleared by the kidneys.",
    ),
    BiomarkerSpec(
        canonical_name="Blood Urea Nitrogen (BUN)",
        body_system="Kidney Health",
        default_unit="mg/dL",
        default_low=8.0,
        default_high=23.0,
        direction="range",
        aliases=("blood urea nitrogen", "bun"),
        description="Nitrogen portion of urea in the blood.",
    ),
    BiomarkerSpec(
        canonical_name="Uric Acid",
        body_system="Kidney Health",
        default_unit="mg/dL",
        default_low=2.5,
        default_high=6.0,
        direction="range",
        aliases=("uric acid",),
        description="Metabolic waste product; high levels can cause gout or kidney stress.",
    ),
    BiomarkerSpec(
        canonical_name="Sodium",
        body_system="Kidney Health",
        default_unit="mmol/L",
        default_low=135.0,
        default_high=145.0,
        direction="range",
        aliases=("sodium",),
        description="Essential electrolyte for fluid balance and nerve function.",
    ),
    BiomarkerSpec(
        canonical_name="Potassium",
        body_system="Kidney Health",
        default_unit="mmol/L",
        default_low=3.5,
        default_high=5.1,
        direction="range",
        aliases=("potassium",),
        description="Electrolyte vital for heart rhythm and muscle function.",
    ),
    BiomarkerSpec(
        canonical_name="Chloride",
        body_system="Kidney Health",
        default_unit="mmol/L",
        default_low=98.0,
        default_high=107.0,
        direction="range",
        aliases=("chloride",),
        description="Electrolyte helping maintain acid-base and fluid balance.",
    ),
    BiomarkerSpec(
        canonical_name="Bicarbonate (HCO3)",
        body_system="Kidney Health",
        default_unit="mmol/L",
        default_low=22.0,
        default_high=29.0,
        direction="range",
        aliases=("bicarbonate", "biocarbonate", "hco3"),
        description="Electrolyte buffer maintaining blood pH balance.",
    ),
    # --- Bone & Muscle ---
    BiomarkerSpec(
        canonical_name="Calcium, Serum",
        body_system="Bone & Muscle",
        default_unit="mg/dL",
        default_low=8.6,
        default_high=10.2,
        direction="range",
        aliases=("calcium",),
        description="Mineral essential for bones, muscles, nerves, and clotting.",
    ),
    BiomarkerSpec(
        canonical_name="Phosphorus, Inorganic",
        body_system="Bone & Muscle",
        default_unit="mg/dL",
        default_low=2.5,
        default_high=4.5,
        direction="range",
        aliases=("phosphorus",),
        description="Mineral working alongside calcium for bone and energy metabolism.",
    ),
    # --- Vitamins ---
    BiomarkerSpec(
        canonical_name="Vitamin B12",
        body_system="Vitamins",
        default_unit="pg/mL",
        default_low=211.0,
        default_high=911.0,
        direction="range",
        aliases=("vitamin b12", "vitamin b-12", "vit b12", "cyanocobalamin", "b12"),
        description="Essential vitamin for nerve health and red blood cell production.",
    ),
    BiomarkerSpec(
        canonical_name="Vitamin D (25-OH)",
        body_system="Vitamins",
        default_unit="ng/mL",
        default_low=30.0,
        default_high=100.0,
        direction="range",
        aliases=("vitamin d", "25-hydroxy", "25-oh vitamin d", "25 oh vitamin d", "vitamin d-25", "vitamin d3"),
        description="Vitamin crucial for calcium absorption, bone health, and immunity.",
    ),
    # --- GI & Liver Health ---
    BiomarkerSpec(
        canonical_name="Bilirubin, Total",
        body_system="GI & Liver Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=1.2,
        direction="lower_better",
        aliases=("bilirubin, total", "bilirubin total", "total bilirubin"),
        description="Pigment processed by the liver from red blood cell breakdown.",
    ),
    BiomarkerSpec(
        canonical_name="Bilirubin, Direct",
        body_system="GI & Liver Health",
        default_unit="mg/dL",
        default_low=0.0,
        default_high=0.3,
        direction="lower_better",
        aliases=("bilirubin conjugated", "bilirubin direct", "direct bilirubin"),
        description="Conjugated bilirubin processed by the liver.",
    ),
    BiomarkerSpec(
        canonical_name="ALT (SGPT)",
        body_system="GI & Liver Health",
        default_unit="U/L",
        default_low=10.0,
        default_high=35.0,
        direction="range",
        aliases=("alanine aminotransferase", "alanine transaminase", "sgpt", "alt"),
        description="Liver enzyme; elevated levels indicate liver cell stress.",
    ),
    BiomarkerSpec(
        canonical_name="AST (SGOT)",
        body_system="GI & Liver Health",
        default_unit="U/L",
        default_low=10.0,
        default_high=50.0,
        direction="range",
        aliases=("aspartate aminotransferase", "sgot", "ast"),
        description="Enzyme found in liver and muscle tissue.",
    ),
    BiomarkerSpec(
        canonical_name="Alkaline Phosphatase (ALP)",
        body_system="GI & Liver Health",
        default_unit="U/L",
        default_low=35.0,
        default_high=104.0,
        direction="range",
        aliases=("alkaline phosphatase", "alp"),
        description="Enzyme linked to bile ducts and bone turnover.",
    ),
    BiomarkerSpec(
        canonical_name="GGT",
        body_system="GI & Liver Health",
        default_unit="U/L",
        default_low=6.0,
        default_high=42.0,
        direction="range",
        aliases=("gamma glutamyl", "ggt"),
        description="Liver and bile duct enzyme.",
    ),
    BiomarkerSpec(
        canonical_name="Total Protein",
        body_system="GI & Liver Health",
        default_unit="g/dL",
        default_low=6.4,
        default_high=8.3,
        direction="range",
        aliases=("protein, total", "total protein", "proteins"),
        description="Total albumin and globulin proteins in the blood.",
    ),
    BiomarkerSpec(
        canonical_name="Albumin",
        body_system="GI & Liver Health",
        default_unit="g/dL",
        default_low=3.5,
        default_high=5.2,
        direction="range",
        aliases=("albumin",),
        description="Main protein synthesized by the liver.",
    ),
    BiomarkerSpec(
        canonical_name="Globulin",
        body_system="GI & Liver Health",
        default_unit="g/dL",
        default_low=2.0,
        default_high=3.5,
        direction="range",
        aliases=("globulin",),
        description="Immune and transport proteins in blood serum.",
    ),
]

CATALOG_BY_NAME: Dict[str, BiomarkerSpec] = {
    spec.canonical_name: spec for spec in BIOMARKER_CATALOG
}


def _clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def match_biomarker(raw_name: str, unit: str = "") -> Optional[BiomarkerSpec]:
    """Map a raw lab parameter name to a canonical BiomarkerSpec."""
    cleaned = _clean_text(raw_name)
    if not cleaned or len(cleaned) < 2:
        return None

    # Disambiguate specific tricky pairs first
    if "hba1c" in cleaned or "glycated" in cleaned or "glycosylated" in cleaned:
        return CATALOG_BY_NAME["HbA1c"]
    if "mean blood glucose" in cleaned or "average blood glucose" in cleaned or "estimated average glucose" in cleaned:
        return CATALOG_BY_NAME["Estimated Average Glucose (eAG)"]
    if "blood urea nitrogen" in cleaned or re.search(r"(?<![a-z0-9])bun(?![a-z0-9])", cleaned):
        return CATALOG_BY_NAME["Blood Urea Nitrogen (BUN)"]
    if "urine" in cleaned and "creatinine" in cleaned:
        return None
    if "absolute" in cleaned:
        return None
    if "non-hdl" in cleaned or "non hdl" in cleaned:
        return CATALOG_BY_NAME["Non-HDL Cholesterol"]
    if "vldl" in cleaned:
        return CATALOG_BY_NAME["VLDL Cholesterol"]
    if "chol / hdl" in cleaned or "cholesterol / hdl" in cleaned or "tc/hdl" in cleaned or "tc / hdl" in cleaned:
        return CATALOG_BY_NAME["Total Cholesterol / HDL Ratio"]
    if "ldl / hdl" in cleaned or "ldl/hdl" in cleaned:
        return None
    if "sgot/sgpt" in cleaned or "ast (sgot) / alt" in cleaned or "ast/alt" in cleaned or "a/g ratio" in cleaned or "albumin/globulin" in cleaned:
        return None
    if "anti-thyroglobulin" in cleaned or "anti thyroglobulin" in cleaned:
        return CATALOG_BY_NAME["Anti-Thyroglobulin Antibody"]
    if "free t3" in cleaned or "ft3" in cleaned:
        return CATALOG_BY_NAME["Free T3 (FT3)"]
    if "free t4" in cleaned or "ft4" in cleaned:
        return CATALOG_BY_NAME["Free T4 (FT4)"]
    if "direct" in cleaned and "bilirubin" in cleaned:
        return CATALOG_BY_NAME["Bilirubin, Direct"]
    if "indirect" in cleaned and "bilirubin" in cleaned:
        return None
    if "mchc" in cleaned or "haemoglobin concentration" in cleaned or "hemoglobin concentration" in cleaned:
        return CATALOG_BY_NAME["MCHC"]
    if "mch" in cleaned or "mean corpuscular haemoglobin" in cleaned or "mean corpuscular hemoglobin" in cleaned:
        return CATALOG_BY_NAME["MCH"]

    # Differential WBC % vs Absolute counts
    unit_clean = _clean_text(unit)
    for wbc_diff in ("neutrophils", "lymphocytes", "eosinophils", "monocytes", "basophils"):
        if cleaned == wbc_diff or cleaned.startswith(wbc_diff + " "):
            if "%" in unit_clean or unit_clean == "":
                return CATALOG_BY_NAME[f"{wbc_diff.capitalize()} (%)"]
            return None

    # General alias matching (longest alias first for specificity)
    candidates: List[Tuple[int, BiomarkerSpec]] = []
    for spec in BIOMARKER_CATALOG:
        for alias in spec.aliases:
            if alias in cleaned:
                # Word-boundary check for short aliases like "hb", "tg", "alt", "ast", "tsh"
                if len(alias) <= 4:
                    if not re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", cleaned):
                        continue
                candidates.append((len(alias), spec))

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]
