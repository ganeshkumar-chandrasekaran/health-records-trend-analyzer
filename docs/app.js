/* 100% Client-Side Offline Health Records Comparator & Trend Analyzer (PWA) */
"use strict";

if (window.pdfjsLib) {
  window.pdfjsLib.GlobalWorkerOptions.workerSrc = "./vendor/pdf.worker.min.js";
}

// --- Biomarker Catalog ---
const CATALOG = [
  { name: "Hemoglobin", sys: "Blood Health", unit: "g/dL", low: 12.0, high: 15.0, dir: "range", aliases: ["haemoglobin", "hemoglobin", "hb"], desc: "Oxygen-carrying protein in red blood cells." },
  { name: "Packed Cell Volume (PCV)", sys: "Blood Health", unit: "%", low: 36.0, high: 46.0, dir: "range", aliases: ["pcv", "packed cell volume", "hematocrit", "haematocrit", "hct"], desc: "Percentage of blood volume made up of red blood cells." },
  { name: "RBC Count", sys: "Blood Health", unit: "Million/uL", low: 4.0, high: 5.5, dir: "range", aliases: ["rbc count", "red blood cell count", "erythrocytes"], desc: "Total red blood cells per microliter." },
  { name: "MCV", sys: "Blood Health", unit: "fL", low: 83.0, high: 101.0, dir: "range", aliases: ["mcv", "mean cell volume", "mean corpuscular volume"], desc: "Average size of red blood cells." },
  { name: "MCH", sys: "Blood Health", unit: "pg", low: 27.0, high: 32.0, dir: "range", aliases: ["mch", "mean corpuscular hb", "mean corpuscular hemoglobin", "mean corpuscular haemoglobin"], desc: "Average hemoglobin per red blood cell." },
  { name: "MCHC", sys: "Blood Health", unit: "g/dL", low: 31.5, high: 34.5, dir: "range", aliases: ["mchc", "mean corpuscular hb concentration", "hemoglobin concentration", "haemoglobin concentration"], desc: "Concentration of hemoglobin inside red blood cells." },
  { name: "RDW-CV", sys: "Blood Health", unit: "%", low: 11.6, high: 14.0, dir: "range", aliases: ["rdw-cv", "r.d.w", "rdw", "red cell distribution width"], desc: "Variation in red blood cell size." },
  { name: "Total WBC Count", sys: "Blood Health", unit: "cells/cu.mm", low: 4000, high: 10000, dir: "range", aliases: ["total leucocyte count", "total leucocytes count", "total leukocyte count", "tlc", "wbc count", "wbc"], desc: "White blood cells defending against infection." },
  { name: "Neutrophils (%)", sys: "Blood Health", unit: "%", low: 40, high: 80, dir: "range", aliases: ["neutrophils"], desc: "Percentage of neutrophils among WBCs." },
  { name: "Lymphocytes (%)", sys: "Blood Health", unit: "%", low: 20, high: 40, dir: "range", aliases: ["lymphocytes"], desc: "Percentage of lymphocytes among WBCs." },
  { name: "Platelet Count", sys: "Blood Health", unit: "cells/cu.mm", low: 150000, high: 410000, dir: "range", aliases: ["platelet count", "platelets", "plt"], desc: "Blood cells responsible for clotting." },
  { name: "ESR", sys: "Blood Health", unit: "mm/hour", low: 0, high: 20, dir: "lower_better", aliases: ["esr", "e.s.r", "erythrocyte sedimentation rate", "sedimentation rate"], desc: "Non-specific marker of inflammation." },
  { name: "HbA1c", sys: "Blood Glucose", unit: "%", low: 4.0, high: 5.6, dir: "lower_better", aliases: ["hba1c", "glycated hemoglobin", "glycosylated hemoglobin", "glycated haemoglobin", "glycosylated haemoglobin"], desc: "Average blood sugar control over 2-3 months." },
  { name: "Estimated Average Glucose (eAG)", sys: "Blood Glucose", unit: "mg/dL", low: 70, high: 117, dir: "lower_better", aliases: ["estimated average glucose", "mean blood glucose", "average blood glucose", "eag"], desc: "Estimated daily blood glucose average." },
  { name: "Fasting Glucose", sys: "Blood Glucose", unit: "mg/dL", low: 70, high: 100, dir: "range", aliases: ["glucose, fasting", "glucose - fasting", "fasting glucose", "fasting blood sugar", "fbs", "fpg"], desc: "Blood sugar level after an overnight fast." },
  { name: "Total Cholesterol", sys: "Heart Health", unit: "mg/dL", low: 0, high: 200, dir: "lower_better", aliases: ["total cholesterol", "cholesterol, total", "cholesterol - total", "serum cholesterol"], desc: "Combined good and bad cholesterol." },
  { name: "Triglycerides", sys: "Heart Health", unit: "mg/dL", low: 0, high: 150, dir: "lower_better", aliases: ["triglycerides", "tg"], desc: "Blood fats linked to cardiovascular risk." },
  { name: "HDL Cholesterol", sys: "Heart Health", unit: "mg/dL", low: 50, high: 100, dir: "higher_better", aliases: ["hdl cholesterol", "hdl-cholesterol", "cholesterol - hdl", "hdl-c"], desc: "Protective 'good' cholesterol." },
  { name: "Non-HDL Cholesterol", sys: "Heart Health", unit: "mg/dL", low: 0, high: 130, dir: "lower_better", aliases: ["non-hdl cholesterol", "non hdl cholesterol"], desc: "All atherogenic cholesterol particles." },
  { name: "LDL Cholesterol", sys: "Heart Health", unit: "mg/dL", low: 0, high: 100, dir: "lower_better", aliases: ["ldl cholesterol", "ldl-cholesterol", "cholesterol - ldl", "ldl-c"], desc: "'Bad' cholesterol linked to plaque buildup." },
  { name: "VLDL Cholesterol", sys: "Heart Health", unit: "mg/dL", low: 0, high: 30, dir: "lower_better", aliases: ["vldl cholesterol", "vldl"], desc: "Very low-density lipoprotein linked to triglycerides." },
  { name: "TSH", sys: "Hormone Health", unit: "uIU/mL", low: 0.34, high: 5.60, dir: "range", aliases: ["tsh", "thyroid stimulating hormone"], desc: "Pituitary hormone regulating thyroid activity." },
  { name: "Total T3", sys: "Hormone Health", unit: "ng/dL", low: 87, high: 178, dir: "range", aliases: ["tri-iodothyronine", "t3, total", "total t3"], desc: "Active thyroid hormone." },
  { name: "Total T4", sys: "Hormone Health", unit: "ug/dL", low: 5.48, high: 14.28, dir: "range", aliases: ["thyroxine", "t4, total", "total t4"], desc: "Primary hormone produced by the thyroid." },
  { name: "Free T3 (FT3)", sys: "Hormone Health", unit: "pg/mL", low: 2.42, high: 4.36, dir: "range", aliases: ["free t3", "ft3"], desc: "Unbound active T3 hormone." },
  { name: "Free T4 (FT4)", sys: "Hormone Health", unit: "ng/dL", low: 0.80, high: 1.68, dir: "range", aliases: ["free t4", "ft4"], desc: "Unbound active T4 hormone." },
  { name: "Creatinine", sys: "Kidney Health", unit: "mg/dL", low: 0.5, high: 1.1, dir: "range", aliases: ["creatinine"], desc: "Waste product filtered by the kidneys." },
  { name: "eGFR", sys: "Kidney Health", unit: "mL/min/1.73m2", low: 60, high: 150, dir: "higher_better", aliases: ["egfr", "estimated glomerular filtration rate"], desc: "Estimated kidney filtration rate." },
  { name: "Urea", sys: "Kidney Health", unit: "mg/dL", low: 13, high: 43, dir: "range", aliases: ["urea"], desc: "Nitrogen waste product cleared by kidneys." },
  { name: "Blood Urea Nitrogen (BUN)", sys: "Kidney Health", unit: "mg/dL", low: 8, high: 23, dir: "range", aliases: ["blood urea nitrogen", "bun"], desc: "Nitrogen portion of urea in blood." },
  { name: "Uric Acid", sys: "Kidney Health", unit: "mg/dL", low: 2.5, high: 6.0, dir: "range", aliases: ["uric acid"], desc: "Metabolic waste product." },
  { name: "Sodium", sys: "Kidney Health", unit: "mmol/L", low: 135, high: 145, dir: "range", aliases: ["sodium"], desc: "Essential electrolyte for fluid balance." },
  { name: "Potassium", sys: "Kidney Health", unit: "mmol/L", low: 3.5, high: 5.1, dir: "range", aliases: ["potassium"], desc: "Electrolyte vital for heart & muscles." },
  { name: "Chloride", sys: "Kidney Health", unit: "mmol/L", low: 98, high: 107, dir: "range", aliases: ["chloride"], desc: "Electrolyte maintaining acid-base balance." },
  { name: "Calcium, Serum", sys: "Bone & Muscle", unit: "mg/dL", low: 8.6, high: 10.2, dir: "range", aliases: ["calcium"], desc: "Mineral essential for bones, muscles & nerves." },
  { name: "Phosphorus, Inorganic", sys: "Bone & Muscle", unit: "mg/dL", low: 2.5, high: 4.5, dir: "range", aliases: ["phosphorus"], desc: "Mineral working with calcium for bone metabolism." },
  { name: "Vitamin B12", sys: "Vitamins", unit: "pg/mL", low: 211, high: 911, dir: "range", aliases: ["vitamin b12", "vitamin b-12", "vit b12", "cyanocobalamin", "b12"], desc: "Essential vitamin for nerves and red blood cells." },
  { name: "Vitamin D (25-OH)", sys: "Vitamins", unit: "ng/mL", low: 30, high: 100, dir: "range", aliases: ["vitamin d", "25-hydroxy", "25-oh vitamin d", "vitamin d3"], desc: "Crucial for calcium absorption and bone health." },
  { name: "Bilirubin, Total", sys: "GI & Liver Health", unit: "mg/dL", low: 0, high: 1.2, dir: "lower_better", aliases: ["bilirubin, total", "bilirubin total", "total bilirubin"], desc: "Pigment processed by the liver." },
  { name: "ALT (SGPT)", sys: "GI & Liver Health", unit: "U/L", low: 10, high: 35, dir: "range", aliases: ["alanine aminotransferase", "alanine transaminase", "sgpt", "alt"], desc: "Liver enzyme indicating liver cell health." },
  { name: "AST (SGOT)", sys: "GI & Liver Health", unit: "U/L", low: 10, high: 50, dir: "range", aliases: ["aspartate aminotransferase", "sgot", "ast"], desc: "Enzyme found in liver and muscle tissue." },
  { name: "Albumin", sys: "GI & Liver Health", unit: "g/dL", low: 3.5, high: 5.2, dir: "range", aliases: ["albumin"], desc: "Main protein synthesized by the liver." },
];
const BY_NAME = Object.fromEntries(CATALOG.map((c) => [c.name, c]));

const UNIT_RE = "(?:mg\\/dL|mg\\/dl|mg%|g\\/dL|g\\/dl|gm\\/dL|gm%|g%|%|fL|Fl|fl|pg\\/mL|pg\\/ml|pg|ng\\/mL|ng\\/ml|ng\\/dL|ug\\/dL|μg\\/dL|uIU\\/mL|μIU\\/mL|mIU\\/L|IU\\/mL|mmol\\/L|mEq\\/L|U\\/L|mm\\/[1Il]st\\s*hr\\.?|mm\\/[1Il]st\\s*hour|mm\\/1\\s*hr\\.?|mm\\s*\\/\\s*hour|mm\\s*\\/\\s*hr\\.?|mm\\/h|cells\\/cu\\.mm|Cells\\/cu\\.mm|Million\\/ul|Million\\/uL|mL\\/min\\/1\\.73m2|mL\\/min\\/1\\.73m²)";

function matchBiomarker(raw, unit = "") {
  const s = raw.trim().toLowerCase().replace(/\s+/g, " ");
  if (!s || s.length < 2) return null;
  if (s.includes("hba1c") || s.includes("glycated") || s.includes("glycosylated")) return BY_NAME["HbA1c"];
  if (s.includes("mean blood glucose") || s.includes("average blood glucose") || s.includes("estimated average glucose")) return BY_NAME["Estimated Average Glucose (eAG)"];
  if (s.includes("blood urea nitrogen") || /\bbun\b/.test(s)) return BY_NAME["Blood Urea Nitrogen (BUN)"];
  if (s.includes("urine") && s.includes("creatinine")) return null;
  if (s.includes("absolute")) return null;
  if (s.includes("non-hdl") || s.includes("non hdl")) return BY_NAME["Non-HDL Cholesterol"];
  if (s.includes("vldl")) return BY_NAME["VLDL Cholesterol"];
  if (s.includes("free t3") || s.includes("ft3")) return BY_NAME["Free T3 (FT3)"];
  if (s.includes("free t4") || s.includes("ft4")) return BY_NAME["Free T4 (FT4)"];
  if (s.includes("mchc") || s.includes("haemoglobin concentration") || s.includes("hemoglobin concentration")) return BY_NAME["MCHC"];
  if (s.includes("mch") || s.includes("mean corpuscular haemoglobin") || s.includes("mean corpuscular hemoglobin")) return BY_NAME["MCH"];
  if (s.includes("ratio")) return null;

  const u = unit.trim().toLowerCase();
  for (const d of ["neutrophils", "lymphocytes"]) {
    if (s === d || s.startsWith(d + " ")) {
      if (u.includes("%") || u === "") return BY_NAME[d[0].toUpperCase() + d.slice(1) + " (%)"];
      return null;
    }
  }

  let best = null;
  let bestLen = 0;
  for (const spec of CATALOG) {
    for (const alias of spec.aliases) {
      if (s.includes(alias)) {
        if (alias.length <= 4 && !new RegExp(`(?<![a-z0-9])${alias.replace(".", "\\.")}(?![a-z0-9])`).test(s)) continue;
        if (alias.length > bestLen) {
          bestLen = alias.length;
          best = spec;
        }
      }
    }
  }
  return best;
}

function parseDateStr(raw) {
  const clean = raw.trim().replace(/,/g, "").replace(/\//g, "-").replace(/\s+/g, "-");
  const months = { jan: 0, feb: 1, mar: 2, apr: 3, may: 4, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, nov: 10, dec: 11 };
  let m = clean.match(/^(\d{1,2})-([a-z]{3,9})-(\d{2,4})$/i);
  if (m) {
    const mon = months[m[2].slice(0, 3).toLowerCase()];
    let yr = parseInt(m[3], 10);
    if (yr < 100) yr += 2000;
    if (mon !== undefined) return new Date(yr, mon, parseInt(m[1], 10));
  }
  m = clean.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (m) return new Date(parseInt(m[1], 10), parseInt(m[2], 10) - 1, parseInt(m[3], 10));
  m = clean.match(/^(\d{1,2})-(\d{1,2})-(\d{4})$/);
  if (m) return new Date(parseInt(m[3], 10), parseInt(m[2], 10) - 1, parseInt(m[1], 10));
  return null;
}

function extractDateFromText(text, fallback) {
  const dv = "(\\d{1,2}[\\/\\-\\s](?:[A-Za-z]{3,9}|\\d{1,2})[\\/\\-\\s],?\\s*\\d{2,4}|\\d{4}[\\/\\-]\\d{1,2}[\\/\\-]\\d{1,2})";
  const pats = [
    new RegExp(`(?:Sample\\s+|Specimen\\s+)?Collect(?:ed|ion)(?:\\s+(?:on|date|at))?\\s*[:\\-]?\\s*${dv}`, "i"),
    new RegExp(`(?:Sample|Specimen)\\s+Date\\s*[:\\-]?\\s*${dv}`, "i"),
    new RegExp(`(?:Registered|Receiv(?:ed|ing))(?:\\s+(?:on|date))?\\s*[:\\-]?\\s*${dv}`, "i"),
    new RegExp(`(?:Reported|Report\\s+Date)(?:\\s+on)?\\s*[:\\-]?\\s*${dv}`, "i"),
    new RegExp(`\\b(\\d{1,2}[\\/\\-\\s][A-Za-z]{3}[\\/\\-\\s]\\d{4})\\b`, "i"),
  ];
  for (const p of pats) {
    const m = text.match(p);
    if (m) {
      const dt = parseDateStr(m[1]);
      if (dt && !isNaN(dt.getTime())) return dt;
    }
  }
  return fallback || new Date();
}

function parseRef(s) {
  if (!s) return [null, null];
  const c = s.replace(/,/g, "");
  let m = c.match(/(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)/);
  if (m) return [parseFloat(m[1]), parseFloat(m[2])];
  m = c.match(/(?:<=|<|≤)\s*(\d+(?:\.\d+)?)/);
  if (m) return [0, parseFloat(m[1])];
  m = c.match(/(?:>=|>|≥)\s*(\d+(?:\.\d+)?)/);
  if (m) return [parseFloat(m[1]), null];
  return [null, null];
}

function classifyStatus(val, low, high, dir) {
  if (dir === "lower_better" && high !== null) {
    if (val <= high) return "IN RANGE";
    return val <= high * 1.15 ? "BORDERLINE" : "OUT OF RANGE";
  }
  if (dir === "higher_better" && low !== null) {
    if (val >= low) return "IN RANGE";
    return val >= low * 0.85 ? "BORDERLINE" : "OUT OF RANGE";
  }
  if (low !== null && high !== null) {
    if (val >= low && val <= high) return "IN RANGE";
    const margin = Math.max(high - low, 0.01) * 0.12;
    return val >= low - margin && val <= high + margin ? "BORDERLINE" : "OUT OF RANGE";
  }
  return "IN RANGE";
}

function extractLinesFromPage(text, reportName, reportDate) {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  const found = {};
  const singleRe = new RegExp(`^([A-Za-z][A-Za-z0-9\\s,./()\\[\\]:–—\\-]{1,80}?)\\s+(\\d[\\d,]*(?:\\.\\d+)?)\\s*\\*?\\s+(${UNIT_RE})(?:\\s+(.*))?$`);
  const valUnitRe = new RegExp(`^(\\d[\\d,]*(?:\\.\\d+)?)\\s*\\*?\\s+(${UNIT_RE})(?:\\s+(.*))?$`);

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const m1 = line.match(singleRe);
    if (m1) {
      const [, rawName, valS, unit, rest] = m1;
      const spec = matchBiomarker(rawName, unit);
      const val = parseFloat(valS.replace(/,/g, ""));
      if (spec && !isNaN(val) && !found[spec.name]) {
        const [rl, rh] = parseRef(rest || "");
        const low = rl !== null ? rl : spec.low;
        const high = rh !== null ? rh : spec.high;
        found[spec.name] = { reportName, reportDate, name: spec.name, sys: spec.sys, value: val, unit, low, high, status: classifyStatus(val, low, high, spec.dir) };
      }
      continue;
    }
    const cleanHdr = line.replace(/^[*•.\s]+/, "");
    const spec = matchBiomarker(cleanHdr, "");
    if (spec && !found[spec.name]) {
      for (let off = 1; off <= 4 && i + off < lines.length; off++) {
        const nxt = lines[i + off];
        const mv = nxt.match(valUnitRe);
        if (mv) {
          const [, valS, unit, rest] = mv;
          const specU = matchBiomarker(cleanHdr, unit);
          const val = parseFloat(valS.replace(/,/g, ""));
          if (specU && !isNaN(val) && !found[specU.name]) {
            const [rl, rh] = parseRef(rest || "");
            const low = rl !== null ? rl : specU.low;
            const high = rh !== null ? rh : specU.high;
            found[specU.name] = { reportName, reportDate, name: specU.name, sys: specU.sys, value: val, unit, low, high, status: classifyStatus(val, low, high, specU.dir) };
          }
          break;
        }
        if (matchBiomarker(nxt.replace(/^[*•.\s]+/, ""), "")) break;
      }
    }
  }
  return Object.values(found);
}

async function parsePdfFile(file) {
  const buf = await file.arrayBuffer();
  const pdf = await window.pdfjsLib.getDocument({ data: buf }).promise;
  const pageTexts = [];
  for (let p = 1; p <= pdf.numPages; p++) {
    const page = await pdf.getPage(p);
    const content = await page.getTextContent();
    // Group text items by Y coordinate to reconstruct lines
    const byY = new Map();
    for (const it of content.items) {
      const y = Math.round(it.transform[5] / 3) * 3;
      if (!byY.has(y)) byY.set(y, []);
      byY.get(y).push({ x: it.transform[4], str: it.str });
    }
    const ys = [...byY.keys()].sort((a, b) => b - a);
    const lines = ys.map((y) => byY.get(y).sort((a, b) => a.x - b.x).map((i) => i.str).join(" ").trim());
    pageTexts.push(lines.join("\n"));
  }
  const fullText = pageTexts.join("\n\n");
  const docDate = extractDateFromText(fullText, new Date());
  const byKey = {};
  for (const pt of pageTexts) {
    const pDate = extractDateFromText(pt, docDate);
    for (const item of extractLinesFromPage(pt, file.name, pDate)) {
      const k = `${item.name}|${fmtDateISO(item.reportDate)}`;
      if (!byKey[k]) byKey[k] = item;
    }
  }
  return Object.values(byKey);
}

// --- Trend Engine ---
function fmtDateISO(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function fmtDateShort(d) {
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "2-digit" });
}
function distFromRange(val, low, high, dir) {
  if (dir === "lower_better" && high !== null) return Math.max(0, val - high);
  if (dir === "higher_better" && low !== null) return Math.max(0, low - val);
  if (low !== null && val < low) return low - val;
  if (high !== null && val > high) return val - high;
  return 0;
}

function analyzeTrends(measurements) {
  const grouped = {};
  for (const m of measurements) {
    if (!grouped[m.name]) grouped[m.name] = [];
    grouped[m.name].push(m);
  }
  const trends = [];
  for (const [name, items] of Object.entries(grouped)) {
    items.sort((a, b) => a.reportDate - b.reportDate);
    const dedup = {};
    for (const it of items) dedup[fmtDateISO(it.reportDate)] = it;
    const series = Object.values(dedup);
    const spec = BY_NAME[name] || { dir: "range", desc: "" };
    const first = series[0];
    const latest = series[series.length - 1];
    const absChange = latest.value - first.value;
    const pctChange = Math.abs(first.value) > 1e-9 ? (absChange / first.value) * 100 : 0;

    let trendLabel = "SINGLE RECORD";
    if (series.length >= 2) {
      if (Math.abs(pctChange) < 2.0) trendLabel = "STABLE";
      else {
        const d1 = distFromRange(first.value, latest.low, latest.high, spec.dir);
        const d2 = distFromRange(latest.value, latest.low, latest.high, spec.dir);
        if (d1 === 0 && d2 === 0) trendLabel = "STABLE";
        else if (d2 < d1) trendLabel = "IMPROVED";
        else if (d2 > d1) trendLabel = "WORSENED";
        else trendLabel = "STABLE";
      }
    }
    trends.push({
      name, sys: latest.sys, unit: latest.unit, desc: spec.desc,
      low: latest.low, high: latest.high, dir: spec.dir,
      numPoints: series.length, firstDate: first.reportDate, latestDate: latest.reportDate,
      firstValue: first.value, latestValue: latest.value, absChange, pctChange,
      latestStatus: latest.status, trendLabel, history: series,
    });
  }
  const pSt = { "OUT OF RANGE": 0, BORDERLINE: 1, "IN RANGE": 2 };
  const pTr = { WORSENED: 0, IMPROVED: 1, STABLE: 2, "SINGLE RECORD": 3 };
  trends.sort((a, b) => (pSt[a.latestStatus] - pSt[b.latestStatus]) || (pTr[a.trendLabel] - pTr[b.trendLabel]) || a.name.localeCompare(b.name));
  return trends;
}

function smartFinding(t) {
  const ref = t.low !== null && t.high !== null ? `healthy range ${t.low}-${t.high} ${t.unit}` : "";
  if (t.numPoints >= 2) {
    const dir = t.absChange > 0 ? "increased" : (t.absChange < 0 ? "decreased" : "remained unchanged");
    const pct = `${t.pctChange >= 0 ? "+" : ""}${t.pctChange.toFixed(1)}%`;
    let tail = `Currently ${t.latestStatus.toLowerCase()}.`;
    if (t.trendLabel === "IMPROVED") tail = `Improving trend moving closer to ${ref || "target"}.`;
    else if (t.trendLabel === "WORSENED") tail = `Worsening trend moving further from ${ref || "target"} (${t.latestStatus}). Discuss with your doctor.`;
    return `${t.name} ${dir} from ${t.firstValue} to ${t.latestValue} ${t.unit} (${pct}) between ${fmtDateShort(t.firstDate)} and ${fmtDateShort(t.latestDate)}. ${tail}`;
  }
  return `Single reading of ${t.latestValue} ${t.unit} on ${fmtDateShort(t.latestDate)} (${t.latestStatus}${ref ? ", " + ref : ""}). Upload another report to track its trend.`;
}

function badgeHTML(lbl) {
  const cls = ["OUT OF RANGE", "WORSENED", "NEEDS ATTENTION"].includes(lbl) ? "b-red"
    : ["BORDERLINE", "NEEDS MONITORING"].includes(lbl) ? "b-amber"
    : ["IN RANGE", "IMPROVED", "IDEAL HEALTH"].includes(lbl) ? "b-green" : "b-gray";
  return `<span class="badge ${cls}">${lbl}</span>`;
}

// --- Crisp HTML5 Canvas Chart (Zero External Libs, Mobile-Safe) ---
function drawTrendCanvas(canvas, t) {
  const dpr = window.devicePixelRatio || 1;
  const W = 640, H = 200;
  canvas.width = W * dpr;
  canvas.height = H * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const padL = 54, padR = 24, padT = 28, padB = 34;
  const pw = W - padL - padR, ph = H - padT - padB;

  const vals = t.history.map((h) => h.value);
  const ys = [...vals];
  if (t.low !== null) ys.push(t.low);
  if (t.high !== null) ys.push(t.high);
  let yMin = Math.min(...ys), yMax = Math.max(...ys);
  const span = Math.max(yMax - yMin, Math.abs(yMax) * 0.15, 1);
  yMin -= span * 0.18;
  yMax += span * 0.22;
  const toY = (v) => padT + ph * (1 - (v - yMin) / (yMax - yMin));

  ctx.fillStyle = "#fffbf7";
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "#fdba74";
  ctx.strokeRect(padL, padT, pw, ph);

  // Shaded green healthy band
  if (t.low !== null && t.high !== null) {
    const yt = Math.max(padT, Math.min(padT + ph, toY(t.high)));
    const yb = Math.max(padT, Math.min(padT + ph, toY(t.low)));
    ctx.fillStyle = "rgba(46, 125, 50, 0.13)";
    ctx.fillRect(padL + 1, yt, pw - 2, yb - yt);
    ctx.fillStyle = "#1b5e20";
    ctx.font = "11px sans-serif";
    ctx.fillText(`Healthy: ${t.low}-${t.high} ${t.unit}`, padL + 6, Math.min(yt + 13, padT + ph - 4));
  }

  // Title (never overlapped by any controls!)
  ctx.fillStyle = "#9a3412";
  ctx.font = "bold 12px sans-serif";
  ctx.fillText(`${t.name} (${t.unit}) — ${t.trendLabel}`, padL, 18);

  // Y ticks
  ctx.fillStyle = "#64748b";
  ctx.font = "10px sans-serif";
  for (const f of [0, 0.5, 1]) {
    const yv = yMin + f * (yMax - yMin);
    ctx.fillText(yv.toFixed(1), 6, toY(yv) + 3);
  }

  // Points & orange line
  const n = vals.length;
  const xs = n === 1 ? [padL + pw / 2] : vals.map((_, i) => padL + 36 + (i / (n - 1)) * (pw - 72));
  const pts = vals.map((v, i) => [xs[i], toY(v)]);

  if (n >= 2) {
    ctx.beginPath();
    ctx.strokeStyle = "#e85d04";
    ctx.lineWidth = 3;
    pts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
    ctx.stroke();
  }

  pts.forEach(([x, y], i) => {
    const st = t.history[i].status;
    ctx.fillStyle = st === "OUT OF RANGE" ? "#d32f2f" : (st === "BORDERLINE" ? "#e85d04" : "#2e7d32");
    ctx.beginPath();
    ctx.arc(x, y, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.fillStyle = "#1f2937";
    ctx.font = "bold 11px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(`${vals[i]}`, x, Math.max(padT + 12, y - 9));
    ctx.fillStyle = "#475569";
    ctx.font = "10px sans-serif";
    ctx.fillText(fmtDateShort(t.history[i].reportDate), x, padT + ph + 16);
    ctx.textAlign = "left";
  });
}

// --- Built-in Anonymized Demo Data (Works Offline Immediately) ---
function getDemoMeasurements() {
  const d1 = new Date(2026, 4, 5), d2 = new Date(2026, 8, 13), d3 = new Date(2026, 9, 13);
  const raw = [
    ["Demo_May2026.pdf", d1, "Hemoglobin", 9.8], ["Demo_Sep2026.pdf", d2, "Hemoglobin", 10.5],
    ["Demo_May2026.pdf", d1, "MCV", 72.7], ["Demo_Sep2026.pdf", d2, "MCV", 76.9],
    ["Demo_May2026.pdf", d1, "ESR", 65], ["Demo_Sep2026.pdf", d2, "ESR", 54],
    ["Demo_May2026.pdf", d1, "TSH", 124.0], ["Demo_Sep2026.pdf", d2, "TSH", 140.0],
    ["Demo_May2026.pdf", d1, "Total T3", 33.3], ["Demo_Sep2026.pdf", d2, "Total T3", 19.5],
    ["Demo_May2026.pdf", d1, "Total T4", 1.2], ["Demo_Sep2026.pdf", d2, "Total T4", 0.82],
    ["Demo_Sep2026.pdf", d2, "HbA1c", 6.4], ["Demo_Oct2026.pdf", d3, "HbA1c", 6.2],
    ["Demo_Sep2026.pdf", d2, "Estimated Average Glucose (eAG)", 137], ["Demo_Oct2026.pdf", d3, "Estimated Average Glucose (eAG)", 131],
    ["Demo_Sep2026.pdf", d2, "LDL Cholesterol", 143.8], ["Demo_Oct2026.pdf", d3, "LDL Cholesterol", 76.0],
    ["Demo_Sep2026.pdf", d2, "HDL Cholesterol", 54], ["Demo_Oct2026.pdf", d3, "HDL Cholesterol", 37],
    ["Demo_Sep2026.pdf", d2, "Triglycerides", 165], ["Demo_Oct2026.pdf", d3, "Triglycerides", 77],
    ["Demo_Sep2026.pdf", d2, "Calcium, Serum", 8.9], ["Demo_Oct2026.pdf", d3, "Calcium, Serum", 6.0],
    ["Demo_Sep2026.pdf", d2, "Phosphorus, Inorganic", 4.6], ["Demo_Oct2026.pdf", d3, "Phosphorus, Inorganic", 5.7],
    ["Demo_Sep2026.pdf", d2, "Creatinine", 0.80], ["Demo_Oct2026.pdf", d3, "Creatinine", 0.50],
    ["Demo_Oct2026.pdf", d3, "Vitamin B12", 706], ["Demo_Oct2026.pdf", d3, "Vitamin D (25-OH)", 30.8],
  ];
  return raw.map(([reportName, reportDate, name, value]) => {
    const s = BY_NAME[name];
    return { reportName, reportDate, name, sys: s.sys, value, unit: s.unit, low: s.low, high: s.high, status: classifyStatus(value, s.low, s.high, s.dir) };
  });
}

// --- Render UI ---
let currentMeasurements = [];
let currentTrends = [];

function renderAll(measurements, label) {
  currentMeasurements = measurements;
  currentTrends = analyzeTrends(measurements);
  const trends = currentTrends;
  const reports = [...new Set(measurements.map((m) => m.reportName))];
  const multiCount = trends.filter((t) => t.numPoints >= 2).length;
  const impCount = trends.filter((t) => t.trendLabel === "IMPROVED").length;
  const worCount = trends.filter((t) => t.trendLabel === "WORSENED").length;
  const outCount = trends.filter((t) => t.latestStatus === "OUT OF RANGE").length;

  document.getElementById("statusMsg").textContent = label;
  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi"><div class="kpi-label">Reports Analyzed</div><div class="kpi-val">${reports.length}</div></div>
    <div class="kpi"><div class="kpi-label">Biomarkers Tracked</div><div class="kpi-val">${trends.length} (${multiCount} multi)</div></div>
    <div class="kpi"><div class="kpi-label">Improving Trends</div><div class="kpi-val">${impCount}</div></div>
    <div class="kpi"><div class="kpi-label">Worsening / Out of Range</div><div class="kpi-val">${worCount} / ${outCount}</div></div>
  `;

  // TAB 1: Overview (Body Systems with clickable rows -> updates mini graph)
  const bySys = {};
  for (const t of trends) (bySys[t.sys] ||= []).push(t);
  const ovEl = document.getElementById("tab-overview");
  ovEl.innerHTML = `<div class="card-grid" id="sysGrid"></div>`;
  const sysGrid = document.getElementById("sysGrid");

  Object.entries(bySys).forEach(([sysName, items], idx) => {
    const out = items.filter((i) => i.latestStatus === "OUT OF RANGE").length;
    const bor = items.filter((i) => i.latestStatus === "BORDERLINE").length;
    const status = out > 0 ? "NEEDS ATTENTION" : (bor > 0 ? "NEEDS MONITORING" : "IDEAL HEALTH");
    const card = document.createElement("div");
    card.className = "card";
    const rowsHtml = items.slice(0, 6).map((t, rIdx) => {
      const prev = t.numPoints >= 2 ? `${t.history[t.history.length - 2].value} (${fmtDateShort(t.history[t.history.length - 2].reportDate)})` : "—";
      const lat = `${t.latestValue} (${fmtDateShort(t.latestDate)})`;
      return `<tr class="selectable ${rIdx === 0 ? "selected-row" : ""}" data-ridx="${rIdx}">
        <td>${t.name}</td><td>${prev}</td><td><b>${lat}</b></td><td>${badgeHTML(t.trendLabel)}</td>
      </tr>`;
    }).join("");
    card.innerHTML = `
      <div class="sys-hdr"><h3>${sysName}</h3>${badgeHTML(status)}</div>
      <div class="table-wrap"><table><thead><tr><th>Parameter</th><th>Previous</th><th>Latest</th><th>Trend</th></tr></thead><tbody>${rowsHtml}</tbody></table></div>
      <canvas class="trend-canvas" id="ovCanvas_${idx}"></canvas>
    `;
    sysGrid.appendChild(card);
    const canvas = card.querySelector("canvas");
    drawTrendCanvas(canvas, items[0]);
    card.querySelectorAll("tr.selectable").forEach((tr) => {
      tr.addEventListener("click", () => {
        card.querySelectorAll("tr.selectable").forEach((r) => r.classList.remove("selected-row"));
        tr.classList.add("selected-row");
        drawTrendCanvas(canvas, items[parseInt(tr.dataset.ridx, 10)]);
      });
    });
  });

  // TAB 2: All Trends + Smart Findings
  const trEl = document.getElementById("tab-trends");
  trEl.innerHTML = `<div class="card-grid" id="trGrid"></div>`;
  const trGrid = document.getElementById("trGrid");
  trends.forEach((t, i) => {
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <div class="sys-hdr"><h3>${t.name}</h3><div>${badgeHTML(t.latestStatus)} ${badgeHTML(t.trendLabel)}</div></div>
      <div class="finding-box"><b>Smart Finding:</b> ${smartFinding(t)}</div>
      <canvas class="trend-canvas" id="trCanvas_${i}"></canvas>
    `;
    trGrid.appendChild(card);
    drawTrendCanvas(card.querySelector("canvas"), t);
  });

  // TAB 3: Side-by-Side Comparison
  const allDates = [...new Set(measurements.map((m) => fmtDateISO(m.reportDate)))].sort();
  const cmpRows = trends.map((t) => {
    const hMap = Object.fromEntries(t.history.map((h) => [fmtDateISO(h.reportDate), h.value]));
    const dateCells = allDates.map((d) => `<td>${hMap[d] !== undefined ? hMap[d] : "—"}</td>`).join("");
    const ref = t.low !== null && t.high !== null ? `${t.low}-${t.high}` : "—";
    return `<tr><td>${t.sys}</td><td><b>${t.name}</b></td><td>${t.unit}</td><td>${ref}</td>${dateCells}<td>${badgeHTML(t.trendLabel)}</td><td>${badgeHTML(t.latestStatus)}</td></tr>`;
  }).join("");
  document.getElementById("tab-compare").innerHTML = `
    <div class="table-wrap"><table>
      <thead><tr><th>Body System</th><th>Biomarker</th><th>Unit</th><th>Ref</th>${allDates.map((d) => `<th>${d}</th>`).join("")}<th>Trend</th><th>Status</th></tr></thead>
      <tbody>${cmpRows}</tbody>
    </table></div>
  `;

  // TAB 4: Clinical Insights
  const priority = trends.filter((t) => t.latestStatus !== "IN RANGE");
  const prioHtml = priority.length
    ? priority.map((t) => `<div class="finding-box"><b>${t.name}</b> (${t.sys}) ${badgeHTML(t.latestStatus)} ${badgeHTML(t.trendLabel)}<br/>${smartFinding(t)}</div>`).join("")
    : `<div class="finding-box">All tracked biomarkers are currently within healthy reference ranges.</div>`;
  document.getElementById("tab-insights").innerHTML = `
    <div class="card">
      <h3 style="margin-top:0;color:var(--heading);">Priority Markers to Discuss with Your Doctor</h3>
      ${prioHtml}
      <p style="font-size:0.82rem;color:var(--muted);margin-top:12px;"><i>Educational summary generated 100% locally on your device. Please consult your doctor for personalised medical advice.</i></p>
    </div>
  `;
}

// --- Event Wiring ---
let uploadedMeasurements = [];
let uploadedFileNames = [];

function renderLoadedFiles() {
  const el = document.getElementById("loadedFiles");
  if (!el) return;
  if (!uploadedFileNames.length) {
    el.innerHTML = "";
    return;
  }
  el.innerHTML = uploadedFileNames
    .map((name) => `<span class="badge b-amber">📄 ${name}</span>`)
    .join("");
}

function clearAllReports() {
  uploadedMeasurements = [];
  uploadedFileNames = [];
  currentMeasurements = [];
  currentTrends = [];
  document.getElementById("fileInput").value = "";
  document.getElementById("statusMsg").textContent = "Cleared — upload a new set of reports or load demo reports.";
  renderLoadedFiles();
  document.getElementById("kpiGrid").innerHTML = "";
  const emptyCard = `<div class="card"><p style="margin:0;color:var(--muted);">No reports loaded. Tap <b>📤 Upload Reports</b> to add your blood test PDFs, or tap <b>📂 Load Demo Reports</b>.</p></div>`;
  document.getElementById("tab-overview").innerHTML = emptyCard;
  document.getElementById("tab-trends").innerHTML = emptyCard;
  document.getElementById("tab-compare").innerHTML = emptyCard;
  document.getElementById("tab-insights").innerHTML = emptyCard;
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

document.getElementById("fileInput").addEventListener("change", async (e) => {
  const files = [...e.target.files];
  if (!files.length) return;
  document.getElementById("statusMsg").textContent = `Parsing ${files.length} report(s) locally...`;
  let addedCount = 0;
  for (const f of files) {
    try {
      if (f.name.toLowerCase().endsWith(".pdf")) {
        const parsed = await parsePdfFile(f);
        if (parsed.length) {
          uploadedMeasurements.push(...parsed);
          if (!uploadedFileNames.includes(f.name)) uploadedFileNames.push(f.name);
          addedCount += parsed.length;
        }
      }
    } catch (err) {
      console.error("Failed to parse", f.name, err);
    }
  }
  e.target.value = "";
  if (!uploadedMeasurements.length) {
    document.getElementById("statusMsg").textContent = "No recognizable lab biomarkers found in uploaded files.";
    return;
  }
  renderLoadedFiles();
  renderAll(uploadedMeasurements, `${uploadedFileNames.length} uploaded report(s) analyzed locally`);
  // Ensure Overview tab is visible and scroll smoothly to results
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
  document.querySelector('.tab-btn[data-tab="overview"]').classList.add("active");
  document.getElementById("tab-overview").classList.add("active");
});

document.getElementById("clearBtn").addEventListener("click", clearAllReports);

document.getElementById("demoBtn").addEventListener("click", () => {
  uploadedMeasurements = [];
  uploadedFileNames = [];
  document.getElementById("fileInput").value = "";
  renderLoadedFiles();
  renderAll(getDemoMeasurements(), "Anonymized Demo Reports (May, Sep, Oct 2026)");
});

document.getElementById("printBtn").addEventListener("click", () => window.print());

document.getElementById("csvBtn").addEventListener("click", () => {
  const allDates = [...new Set(currentMeasurements.map((m) => fmtDateISO(m.reportDate)))].sort();
  const header = ["Body System", "Biomarker", "Unit", ...allDates, "Trend", "Status"];
  const lines = [header.join(",")];
  for (const t of currentTrends) {
    const hMap = Object.fromEntries(t.history.map((h) => [fmtDateISO(h.reportDate), h.value]));
    lines.push([`"${t.sys}"`, `"${t.name}"`, `"${t.unit}"`, ...allDates.map((d) => hMap[d] ?? ""), t.trendLabel, t.latestStatus].join(","));
  }
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "health_trends_comparison.csv";
  a.click();
});

// Load anonymized demo reports by default
renderAll(getDemoMeasurements(), "Anonymized Demo Reports (May, Sep, Oct 2026)");
