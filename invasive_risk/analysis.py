"""Model comparison, sensitivity analysis, batch assessment and reports.

No Streamlit dependency, so everything here can be unit-tested.
"""

import csv
import io
import itertools

from .fuzzy_model import (
    DEFAULT_HAMACHER_P,
    LABEL_INDEX,
    LABELS,
    MODEL_NAMES,
    assess,
    round_half_up,
)

INPUT_KEYS = ["sf", "asr", "via", "ldd", "vrs", "sgr", "ha", "nmd"]
NUMERIC_KEYS = ["sf", "asr", "via", "ldd"]
LINGUISTIC_KEYS = ["vrs", "sgr", "ha", "nmd"]

INPUT_NAMES = {
    "sf": "Seeds per fruit (SF)",
    "asr": "Annual seed rain / m² (ASR)",
    "via": "Seed viability, months (VIA)",
    "ldd": "Long-distance dispersal, 0–10 (LDD)",
    "vrs": "Vegetative reproduction (VRS)",
    "sgr": "Seed germination requirement (SGR)",
    "ha": "Human activity (HA)",
    "nmd": "Natural & man-made disturbance (NMD)",
}

NUMERIC_LIMITS = {"sf": (0, 100000), "asr": (0, 1e7), "via": (0, 2000), "ldd": (0, 10)}

ABBREVIATIONS = {"U": "Unlikely", "VL": "Very Low", "L": "Low", "M": "Medium",
                 "H": "High", "VH": "Very High", "EH": "Extremely High"}


def run(inputs, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half", monotone=False):
    return assess(*(inputs[k] for k in INPUT_KEYS), model=model, p=p,
                  model3_quantifier=model3_quantifier, monotone=monotone)


# ---------------------------------------------------------------------------
# Model comparison
# ---------------------------------------------------------------------------
def compare_models(inputs, p=DEFAULT_HAMACHER_P, monotone=False):
    rows = []
    for model, q3 in (("I", None), ("II", None), ("III", "At least half"), ("III", "Most")):
        r = run(inputs, model, p, q3 or "At least half", monotone=monotone)
        rows.append({
            "Model": MODEL_NAMES[model] + (f" ({q3})" if q3 else ""),
            "Quantifier": r["quantifier"],
            "MIS": r["main_factors"]["MIS"],
            "Risk level": r["risk"],
        })
    return rows


# ---------------------------------------------------------------------------
# Sensitivity analysis
# ---------------------------------------------------------------------------
def _numeric_variants(key, value):
    lo, hi = NUMERIC_LIMITS[key]
    if key == "ldd":
        cands = [value - 2, value - 1, value + 1, value + 2]
    else:
        cands = [value * f for f in (0.5, 0.75, 1.25, 1.5)]
    out = []
    for c in cands:
        c = min(hi, max(lo, c))
        if c != value and c not in out:
            out.append(c)
    return out


def linguistic_sensitivity(inputs, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half", monotone=False):
    """Risk level for every possible label of each linguistic input."""
    rows = []
    for key in LINGUISTIC_KEYS:
        row = {"Input": INPUT_NAMES[key]}
        for lab in LABELS:
            r = run({**inputs, key: lab}, model, p, model3_quantifier, monotone=monotone)["risk"]
            row[lab] = r + (" ◀" if lab == inputs[key] else "")
        rows.append(row)
    return rows


def numeric_sensitivity(inputs, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half", monotone=False):
    """Dispersal level and risk when each numeric input is changed on its own."""
    rows = []
    for key in NUMERIC_KEYS:
        for v in [inputs[key]] + _numeric_variants(key, inputs[key]):
            r = run({**inputs, key: v}, model, p, model3_quantifier, monotone=monotone)
            rows.append({
                "Input": INPUT_NAMES[key],
                "Value": v,
                "Current": "◀" if v == inputs[key] else "",
                "Dispersal score": round(r["dispersal"]["score"], 4),
                "Dispersal level": r["main_factors"]["DIS"],
                "Risk level": r["risk"],
            })
    return rows


def hamacher_sensitivity(inputs, model, model3_quantifier="At least half", monotone=False):
    rows = []
    for i in range(11):
        p = i / 10
        r = run(inputs, model, p, model3_quantifier, monotone=monotone)
        rows.append({"p": p, "Dispersal score": round(r["dispersal"]["score"], 4),
                     "Dispersal level": r["main_factors"]["DIS"], "Risk level": r["risk"]})
    return rows


def stability(inputs, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half", monotone=False):
    """Share of small single-input changes that leave the risk level unchanged.

    Small change: one label up or down for linguistic inputs, x0.75 / x1.25 for
    SF, ASR and VIA, +/-1 for LDD, and p = 0 or 1 for the Hamacher parameter.
    """
    base = run(inputs, model, p, model3_quantifier, monotone=monotone)["risk"]
    changes = []
    for key in LINGUISTIC_KEYS:
        i = LABEL_INDEX[inputs[key]]
        for j in (i - 1, i + 1):
            if 0 <= j < len(LABELS):
                changes.append((f"{INPUT_NAMES[key]} → {LABELS[j]}", {**inputs, key: LABELS[j]}, p))
    for key in NUMERIC_KEYS:
        lo, hi = NUMERIC_LIMITS[key]
        steps = (inputs[key] - 1, inputs[key] + 1) if key == "ldd" else (inputs[key] * 0.75, inputs[key] * 1.25)
        for v in steps:
            v = min(hi, max(lo, v))
            if v != inputs[key]:
                changes.append((f"{INPUT_NAMES[key]} → {v:g}", {**inputs, key: v}, p))
    for pv in (0.0, 1.0):
        if pv != p:
            changes.append((f"Hamacher p → {pv:g}", inputs, pv))

    flips = []
    for desc, inp, pv in changes:
        r = run(inp, model, pv, model3_quantifier, monotone=monotone)["risk"]
        if r != base:
            flips.append({"Change": desc, "New risk level": r})
    return {"base": base, "tested": len(changes), "unchanged": len(changes) - len(flips), "flips": flips}


# ---------------------------------------------------------------------------
# Batch assessment
# ---------------------------------------------------------------------------
BATCH_COLUMNS = ["species"] + INPUT_KEYS


def template_csv():
    rows = [
        ["Example species A", 100, 10000, 12, 3, "Medium", "Medium", "High", "Medium"],
        ["Example species B", 500, 150000, 60, 8, "High", "VH", "H", "M"],
    ]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(BATCH_COLUMNS)
    w.writerows(rows)
    return buf.getvalue()


def parse_label(value):
    s = str(value).strip()
    if s.upper() in ABBREVIATIONS:
        return ABBREVIATIONS[s.upper()]
    for lab in LABELS:
        if s.lower() == lab.lower():
            return lab
    raise ValueError(f"'{s}' is not a risk label (use {', '.join(LABELS)} or {', '.join(ABBREVIATIONS)})")


def parse_row(row):
    """Validate one CSV row. Returns (inputs, errors)."""
    inputs, errors = {}, []
    for key in NUMERIC_KEYS:
        raw = str(row.get(key, "")).strip()
        try:
            v = float(raw)
        except ValueError:
            errors.append(f"{key}: '{raw}' is not a number")
            continue
        lo, hi = NUMERIC_LIMITS[key]
        if not lo <= v <= hi:
            errors.append(f"{key}: {v:g} is outside {lo:g}–{hi:g}")
            continue
        inputs[key] = v
    for key in LINGUISTIC_KEYS:
        try:
            inputs[key] = parse_label(row.get(key, ""))
        except ValueError as e:
            errors.append(f"{key}: {e}")
    return inputs, errors


MODELS_IN_BATCH = (("model_I", "I"), ("model_II", "II"), ("model_III", "III"))


def _read_batch(csv_text):
    """Parse a batch CSV. Returns (records, has_nra, problem).

    Each record: {"line", "species", "inputs", "errors", "nra"}. The optional
    'nra' column holds a known risk level (e.g. from an expert assessment) to
    compare the models against.
    """
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    if reader.fieldnames is None:
        return [], False, "The file is empty."
    fields = {f.strip().lower(): f for f in reader.fieldnames if f}
    missing = [c for c in BATCH_COLUMNS if c not in fields]
    if missing:
        return [], False, f"Missing column(s): {', '.join(missing)}. Expected: {', '.join(BATCH_COLUMNS)}."
    has_nra = "nra" in fields

    records = []
    for n, raw in enumerate(reader, start=2):  # line 1 is the header
        row = {c: raw.get(fields[c], "") for c in BATCH_COLUMNS}
        nra_raw = str(raw.get(fields["nra"], "") or "").strip() if has_nra else ""
        if not any(str(v).strip() for v in row.values()) and not nra_raw:
            continue
        inputs, errors = parse_row(row)
        nra = None
        if nra_raw:
            try:
                nra = parse_label(nra_raw)
            except ValueError as e:
                errors.append(f"nra: {e}")
        records.append({"line": n, "species": str(row["species"]).strip(), "inputs": inputs,
                        "errors": errors, "nra": nra})
    if not records:
        return [], has_nra, "The file has a header but no data rows."
    return records, has_nra, None


def batch_assess(csv_text, p=DEFAULT_HAMACHER_P, monotone=False):
    """Assess every row of a CSV with all three models.

    Returns (result_rows, problem) where problem is a message if the file
    itself cannot be used.
    """
    records, has_nra, problem = _read_batch(csv_text)
    if problem:
        return [], problem
    results = []
    for rec in records:
        out = {"line": rec["line"], "species": rec["species"]}
        if has_nra:
            out["nra"] = rec["nra"] or ""
        if rec["errors"]:
            out.update({"dispersal_score": None, "dispersal_level": "", "model_I": "", "model_II": "",
                        "model_II_2tuple": "", "model_III": "", "error": "; ".join(rec["errors"])})
        else:
            inputs = rec["inputs"]
            r2 = run(inputs, "II", p, monotone=monotone)
            out.update({
                "dispersal_score": round(r2["dispersal"]["score"], 4),
                "dispersal_level": r2["main_factors"]["DIS"],
                "model_I": run(inputs, "I", p, monotone=monotone)["risk"],
                "model_II": r2["risk"],
                "model_II_2tuple": r2["two_tuple"]["text"],
                "model_III": run(inputs, "III", p, monotone=monotone)["risk"],
                "error": "",
            })
        results.append(out)
    return results, None


# ---------------------------------------------------------------------------
# Validation against known risk levels (e.g. NRA, or another country's lists)
# ---------------------------------------------------------------------------
def weighted_kappa(pairs):
    """Quadratic weighted Cohen's kappa for (predicted, reference) label pairs.

    1 = perfect agreement, 0 = no better than chance. Near-misses count as
    partly right, which suits an ordered seven-level scale. None if undefined.
    """
    pairs = [(LABEL_INDEX[a], LABEL_INDEX[b]) for a, b in pairs if a and b]
    n = len(pairs)
    if n < 2:
        return None
    pa = [0] * len(LABELS)
    pb = [0] * len(LABELS)
    for a, b in pairs:
        pa[a] += 1
        pb[b] += 1
    T = len(LABELS) - 1
    w = lambda i, j: (i - j) ** 2 / T ** 2  # noqa: E731
    observed = sum(w(a, b) for a, b in pairs) / n
    expected = sum(w(i, j) * pa[i] * pb[j] for i in range(len(LABELS)) for j in range(len(LABELS))) / n ** 2
    if expected == 0:
        return None
    return 1 - observed / expected


def agreement(pairs):
    """pairs: list of (predicted_label, reference_label). Returns a summary dict."""
    pairs = [(a, b) for a, b in pairs if a and b]
    n = len(pairs)
    if not n:
        return {"n": 0, "exact": 0, "within_one": 0, "mean_abs_diff": None, "bias": None, "kappa": None}
    diffs = [LABEL_INDEX[a] - LABEL_INDEX[b] for a, b in pairs]
    return {
        "n": n,
        "exact": sum(d == 0 for d in diffs),
        "within_one": sum(abs(d) <= 1 for d in diffs),
        "mean_abs_diff": sum(abs(d) for d in diffs) / n,
        "bias": sum(diffs) / n,  # > 0: the model rates higher than the reference
        "kappa": weighted_kappa(pairs),
    }


def validation_report(csv_text, p=DEFAULT_HAMACHER_P, monotone=False):
    """Compare all models with the 'nra' column of a batch CSV.

    Returns (report, problem). report has per-model agreement, the disagreeing
    rows, and how agreement changes with the Hamacher parameter p.
    """
    records, has_nra, problem = _read_batch(csv_text)
    if problem:
        return None, problem
    if not has_nra:
        return None, "Add an 'nra' column with the known risk level of each species to validate the models."
    usable = [r for r in records if not r["errors"] and r["nra"]]
    if not usable:
        return None, "No row has both valid inputs and a known 'nra' level."

    def predictions(pv):
        return {key: [run(r["inputs"], m, pv, monotone=monotone)["risk"] for r in usable]
                for key, m in MODELS_IN_BATCH}

    preds = predictions(p)
    ref = [r["nra"] for r in usable]
    summary = []
    for key, model in MODELS_IN_BATCH:
        a = agreement(list(zip(preds[key], ref)))
        summary.append({
            "Model": MODEL_NAMES[model],
            "Species": a["n"],
            "Exact match": f"{a['exact']} ({a['exact'] / a['n']:.0%})",
            "Within one level": f"{a['within_one']} ({a['within_one'] / a['n']:.0%})",
            "Mean level difference": round(a["mean_abs_diff"], 2),
            "Bias (+ = model higher)": round(a["bias"], 2),
            "Weighted kappa": None if a["kappa"] is None else round(a["kappa"], 2),
        })
    mismatches = [
        {"line": r["line"], "species": r["species"], "nra": r["nra"],
         **{key: preds[key][i] for key, _ in MODELS_IN_BATCH}}
        for i, r in enumerate(usable)
        if any(preds[key][i] != r["nra"] for key, _ in MODELS_IN_BATCH)
    ]
    sweep = []
    for i in range(11):
        pv = i / 10
        pp = predictions(pv)
        row = {"p": pv}
        for key, model in MODELS_IN_BATCH:
            row[f"Model {model} exact"] = agreement(list(zip(pp[key], ref)))["exact"]
        sweep.append(row)
    return {"summary": summary, "mismatches": mismatches, "p_sweep": sweep,
            "skipped": len(records) - len(usable), "n": len(usable)}, None


def paper_agreement(rows):
    """Agreement between Model II and NRA in the paper's Tables 6 and 7."""
    out = []
    for dataset in sorted({r["Dataset"] for r in rows}):
        sub = [r for r in rows if r["Dataset"] == dataset]
        a = agreement([(r["Model II"], r["NRA"]) for r in sub])
        out.append({
            "Dataset": dataset,
            "Species": a["n"],
            "Model II = NRA": a["exact"],
            "Within one level": a["within_one"],
            "Weighted kappa": None if a["kappa"] is None else round(a["kappa"], 2),
            "Differ": ", ".join(f"{r['Invasive species']} ({r['Model II']} vs {r['NRA']})"
                                for r in sub if r["Model II"] != r["NRA"]),
        })
    return out


# ---------------------------------------------------------------------------
# Uncertain inputs: a range of labels per linguistic factor
# ---------------------------------------------------------------------------
def central_label(lo, hi):
    """Middle of a label range; halves round up (the precautionary choice)."""
    return LABELS[round_half_up((LABEL_INDEX[lo] + LABEL_INDEX[hi]) / 2)]


def range_outcomes(inputs, ranges, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half", monotone=False):
    """Run every combination of labels inside the given ranges.

    ranges: {key: (low_label, high_label)} for any of vrs, sgr, ha, nmd.
    Returns {"combinations": n, "counts": {label: count}, "lowest", "highest"}.
    """
    keys = [k for k in LINGUISTIC_KEYS if k in ranges and ranges[k][0] != ranges[k][1]]
    spans = [LABELS[LABEL_INDEX[ranges[k][0]]:LABEL_INDEX[ranges[k][1]] + 1] for k in keys]
    counts = {lab: 0 for lab in LABELS}
    total = 0
    for combo in itertools.product(*spans):
        r = run({**inputs, **dict(zip(keys, combo))}, model, p, model3_quantifier, monotone=monotone)["risk"]
        counts[r] += 1
        total += 1
    seen = [lab for lab in LABELS if counts[lab]]
    return {"combinations": total, "counts": counts, "lowest": seen[0], "highest": seen[-1],
            "varied": keys}


def rows_to_csv(rows):
    if not rows:
        return ""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def monotone_note(result):
    """One sentence on the monotone correction, or "" if it was not used."""
    mono = result.get("monotone")
    if not mono:
        return ""
    if LABEL_INDEX[result["risk"]] > LABEL_INDEX[mono["risk_paper"]]:
        return (f"Monotone correction applied (extension, not in the paper): it raised the result from "
                f"{mono['risk_paper']} (the paper's model) to {result['risk']}, because inputs at or below "
                f"these give a higher risk.")
    return "Monotone correction applied (extension, not in the paper); it did not change this result."


def markdown_report(inputs, result, species=""):
    d = result["dispersal"]
    lines = [
        "# Invasion risk assessment report",
        "",
        f"**Species:** {species or 'not given'}  ",
        f"**Model:** {MODEL_NAMES[result['model']]}  ",
        f"**Risk level:** {result['risk']}",
        "",
        *([monotone_note(result), ""] if monotone_note(result) else []),
        "Method: Peiris, Chakraverty, Perera & Ranwala (2017), *Applied Soft Computing* 59, 326–339.",
        "",
        "## Inputs",
        "",
        "| Input | Value |",
        "|---|---|",
    ]
    lines += [f"| {INPUT_NAMES[k]} | {inputs[k]:g} |" if k in NUMERIC_KEYS else f"| {INPUT_NAMES[k]} | {inputs[k]} |"
              for k in INPUT_KEYS]
    lines += [
        "",
        "## Dispersal sub-model",
        "",
        "| Sub-factor | Membership | After category adjustment |",
        "|---|---|---|",
    ]
    lines += [f"| {k} | {d['raw'][k]:.4f} | {d['adjusted'][k]:.4f} |" for k in ("SF", "ASR", "VIA", "LDD")]
    lines += [
        "",
        f"Category {d['category']}; Hamacher intersection (p = {result['hamacher_p']:.2f}) = {d['intersection']:.4f}; "
        f"dispersal score = {d['score']:.4f} → **{d['label']}**",
        "",
        "## Aggregation",
        "",
        "| Factor | Level |",
        "|---|---|",
    ]
    lines += [f"| {k} | {v} |" for k, v in result["main_factors"].items()]
    weights = ", ".join(f"{w:.3f}" for w in result["quantifier_weights"])
    lines += [
        "",
        f"Quantifier: {result['quantifier']} ({result['case']}); weights [{weights}]",
        "",
        f"**Final risk level: {result['risk']}**",
        "",
        "_This is a decision-support result. Combine it with expert judgement and local ecological knowledge._",
        "",
    ]
    return "\n".join(lines)
