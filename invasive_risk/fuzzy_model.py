"""Fuzzy linguistic invasion-risk models (Models I, II and III).

Implements Peiris, Chakraverty, Perera & Ranwala (2017), "Novel fuzzy linguistic
based mathematical model to assess risk of invasive alien plant species",
Applied Soft Computing 59, 326-339. Equation, definition and table numbers in
the comments refer to that paper.

Where the paper is ambiguous, the choice made here is stated in a comment
marked "Interpretation".
"""

import math

# ---------------------------------------------------------------------------
# Linguistic term set S (Section 3, Fig. 2)
# ---------------------------------------------------------------------------
LABELS = ["Unlikely", "Very Low", "Low", "Medium", "High", "Very High", "Extremely High"]
LABEL_INDEX = {lab: i for i, lab in enumerate(LABELS)}
T = len(LABELS) - 1  # index of the top label (s6)

# (a, l, r): peak, left width, right width
LINGUISTIC_TFS = {
    "Unlikely": (0.0, 0.0, 0.16),
    "Very Low": (0.16, 0.16, 0.18),
    "Low": (0.34, 0.18, 0.16),
    "Medium": (0.5, 0.16, 0.16),
    "High": (0.66, 0.16, 0.18),
    "Very High": (0.84, 0.18, 0.16),
    "Extremely High": (1.0, 0.16, 0.0),
}

# Table 5: linguistic importance weights
MAIN_FACTOR_WEIGHTS = {"DIS": "Very High", "VRS": "Very High", "SGR": "Medium", "MIS": "High"}
MIS_SUB_WEIGHTS = {"HA": "High", "NMD": "Medium"}

# Fuzzy linguistic quantifiers (Section 5.1, Fig. 7). None = "Mean" (w_i = 1/n).
QUANTIFIERS = {
    "Mean": None,
    "Most": (0.3, 0.8),
    "At least half": (0.0, 0.5),
}

# Interpretation: Eq. (10) only constrains 0 <= p <= 1; the paper never states
# the value it used. 0.5 is this tool's default and can be changed by the user.
DEFAULT_HAMACHER_P = 0.5


def neg(idx):
    """Negation operator: Neg(s_i) = s_(T-i)."""
    return T - idx


def round_half_up(x):
    """The 'usual' rounding of Definition 3 (0.5 -> 1, -0.5 -> -1).

    Python's built-in round() rounds halves to even, which differs.
    """
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


# ---------------------------------------------------------------------------
# Membership functions of the dispersal sub-factors (Eqs. 2-5)
# ---------------------------------------------------------------------------
def ua_sf(x):
    """Eq. (2): number of seeds per fruit."""
    x = float(x)
    if x < 1:
        return 1.0
    if x <= 501:
        return 1 - 2 * ((x - 1) / 1000) ** 2
    if x <= 1001:
        return 2 * ((x - 1001) / 1000) ** 2
    return 0.0


def ub_asr(x):
    """Eq. (3): annual seed production per m^2."""
    x = float(x)
    if x < 10000:
        return 2 * (10000 - x) ** 2 / 8e8 + 0.75
    if x < 100000:
        return 2 * (100000 - x) ** 2 / 5.4e10 + 0.45
    if x <= 10e6:
        return 2 * (10e6 - x) ** 2 / 4.356e14
    return 0.0


def uc_via(x):
    """Eq. (4): viability of seeds in months."""
    x = float(x)
    if x < 3:
        return 1.0
    if x < 602:
        return 1 - 2 * (x - 3) ** 2 / 2376060
    if x <= 1200:
        return 2 * (1200 - x) ** 2 / 1028572
    return 0.0


def ud_ldd(x):
    """Eq. (5): long-distance dispersal strength on a 0-10 scale."""
    x = float(x)
    if x < 2:
        return 1 - 2 * x ** 2 / 160
    if x < 5:
        return 0.95 - 2 * (x - 2) ** 2 / 60
    if x <= 10:
        return 2 * (10 - x) ** 2 / 77
    return 0.0


def hamacher_tnorm(a, b, p=DEFAULT_HAMACHER_P):
    """Eq. (10): Hamacher t-norm, 0 <= p <= 1."""
    den = p + (1 - p) * (a + b - a * b)
    if den <= 0:  # only when a = b = 0 and p = 0
        return 0.0
    return a * b / den


def dispersal_category(sf, asr, via_months):
    """Section 4.2: choose the dispersal category.

    Interpretation: Category II is a subset of Category I, so it is tested first.
    Categories I and III overlap for 100 <= SF <= 200 with ASR >= 100000; there
    the paper's listing order is kept and Category I wins.
    """
    if asr <= 20000 and via_months <= 120 and sf <= 200:
        return "II"
    if sf <= 200:
        return "I"
    if asr >= 100000 and sf >= 100:
        return "III"
    return "IV"


# Exponents applied to the membership functions per category (Eqs. 11-12)
CATEGORY_EXPONENTS = {
    "I": {"SF": 6.0},
    "II": {"SF": 6.0, "VIA": 73.5},  # paper prints U_A^6 and U_C^73.5
    "III": {"SF": 0.5},
    "IV": {},
}


def _dispersal_score(sf, asr, via_months, ldd, p):
    raw = {"SF": ua_sf(sf), "ASR": ub_asr(asr), "VIA": uc_via(via_months), "LDD": ud_ldd(ldd)}
    category = dispersal_category(sf, asr, via_months)
    adjusted = dict(raw)
    for key, power in CATEGORY_EXPONENTS[category].items():
        adjusted[key] = raw[key] ** power
    h = hamacher_tnorm(adjusted["SF"], adjusted["ASR"], p)
    h = hamacher_tnorm(h, adjusted["VIA"], p)
    h = hamacher_tnorm(h, adjusted["LDD"], p)
    return raw, category, adjusted, h, 1 - h


# Extension (not in the paper): category boundaries. The categories partition
# (SF, ASR, VIA) into boxes, and inside each box the score rises with every
# trait. Each entry is the highest value of the box below a boundary.
_BOX_TOPS = {
    "sf": [200.0],
    "asr": [20000.0, math.nextafter(100000.0, 0.0)],
    "via": [120.0],
}


def monotone_dispersal_point(sf, asr, via_months, ldd, p=DEFAULT_HAMACHER_P):
    """Extension: the point that gives the monotone (precautionary) score.

    The paper's score can fall when a trait rises across a category boundary
    (e.g. SF 200 -> 201). The smallest monotone function above the score is
    the maximum of the score over all trait values at or below the given ones.
    Because the score rises inside each category box, that maximum is reached
    at a box's top corner, so only these few candidates need checking.
    Returns (score, (sf, asr, via)).
    """
    cands = {
        "sf": [sf] + [t for t in _BOX_TOPS["sf"] if t < sf],
        "asr": [asr] + [t for t in _BOX_TOPS["asr"] if t < asr],
        "via": [via_months] + [t for t in _BOX_TOPS["via"] if t < via_months],
    }
    best = None
    for a in cands["sf"]:
        for b in cands["asr"]:
            for c in cands["via"]:
                score = _dispersal_score(a, b, c, ldd, p)[4]
                if best is None or score > best[0] + 1e-12:
                    best = (score, (a, b, c))
    return best


def compute_dispersal(sf, asr, via_months, ldd, p=DEFAULT_HAMACHER_P, monotone=False):
    """Dispersal sub-model (Section 4). Returns a dict with every step.

    monotone=True (extension): use the monotone score, see
    monotone_dispersal_point(). The dict then has "monotone_from" set to the
    (SF, ASR, VIA) point used when it differs from the input, else None.
    """
    raw, category, adjusted, h, score = _dispersal_score(sf, asr, via_months, ldd, p)
    result = {
        "raw": raw,
        "category": category,
        "adjusted": adjusted,
        "intersection": h,
        "score": score,
        "label": numeric_to_label(score),
        "monotone_from": None,
    }
    if monotone:
        best, point = monotone_dispersal_point(sf, asr, via_months, ldd, p)
        if best > score + 1e-12:
            result.update(score=best, label=numeric_to_label(best), monotone_from=point,
                          score_original=score, label_original=result["label"])
    return result


# ---------------------------------------------------------------------------
# Numerical -> linguistic transformation (Definition 2, Eqs. 13-18)
# ---------------------------------------------------------------------------
def characteristic_values(label):
    """G1 (centre of gravity, Eq. 15), G2 (value, Eq. 17), G3 (maximum, Eq. 18)."""
    a, l, r = LINGUISTIC_TFS[label]
    x1, x2, x3 = a - l, a, a + r
    g1 = (x1 + x2 + x3) / 3
    g2 = x2 + ((x3 - x2) - (x2 - x1)) / 6
    g3 = x2
    return g1, g2, g3


def label_distances(q):
    """h(q, l_t) for every label (Eq. 13, c = 3)."""
    out = {}
    for lab, (a, l, r) in LINGUISTIC_TFS.items():
        if not (a - l <= q <= a + r):
            out[lab] = 3.0
        else:
            out[lab] = sum((q - g) ** 2 for g in characteristic_values(lab))
    return out


def numeric_to_label(q):
    dist = label_distances(q)
    return min(LABELS, key=lambda lab: dist[lab])


# ---------------------------------------------------------------------------
# Quantifier weights (Eqs. 19-20) and the LOWA operator (Definition 3)
# ---------------------------------------------------------------------------
def quantifier_q(r, a, b):
    if r < a:
        return 0.0
    if r > b:
        return 1.0
    return (r - a) / (b - a)


def quantifier_weights(n, quantifier="Mean"):
    """OWA weights from a quantifier name in QUANTIFIERS."""
    params = QUANTIFIERS[quantifier]
    if params is None:
        return [1.0 / n] * n
    a, b = params
    return [quantifier_q(i / n, a, b) - quantifier_q((i - 1) / n, a, b) for i in range(1, n + 1)]


def _convex_combination(idxs, weights):
    """Recursive convex combination C^m of labels sorted in descending order."""
    if len(idxs) == 1:
        return idxs[0]
    w1 = weights[0]
    rest_sum = sum(weights[1:])
    if rest_sum <= 1e-12:  # w1 = 1: the rest carries no weight
        return idxs[0]
    beta = [w / rest_sum for w in weights[1:]]
    j = idxs[0]
    i = _convex_combination(idxs[1:], beta)
    # w1 (.) s_j (+) (1-w1) (.) s_i = s_k, k = min(T, i + round(w1 (j - i))), s_j >= s_i
    return min(T, i + round_half_up(w1 * (j - i)))


def lowa(labels, quantifier="Mean"):
    """LOWA operator (Definition 3) guided by a fuzzy linguistic quantifier.

    Interpretation: "Mean" is the plain average of the label indices, rounded
    once. The paper calls it "a pure averaging quantifier" (Eq. 20), and its
    Model I results (Tables 3 and 4) fit that reading for all 37 species. The
    pairwise recursion, which rounds at every step, fits only 24 of them: no
    ratings at all give the published results for the other 13. The other
    quantifiers use the recursion, as in the paper's worked examples.
    See tests/test_paper_reproduction.py.
    """
    if QUANTIFIERS[quantifier] is None:
        return LABELS[round_half_up(sum(LABEL_INDEX[l] for l in labels) / len(labels))]
    idxs = sorted((LABEL_INDEX[l] for l in labels), reverse=True)
    weights = quantifier_weights(len(idxs), quantifier)
    return LABELS[_convex_combination(idxs, weights)]


def lwa_min(pairs, quantifier="Mean"):
    """LWA operator (Definition 4) with the classical MIN as transformation g.

    pairs: list of (importance_label, value_label). Returns (result, transformed).
    """
    transformed = [LABELS[min(LABEL_INDEX[w], LABEL_INDEX[a])] for w, a in pairs]
    return lowa(transformed, quantifier), transformed


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
def model2_quantifier(dis, vrs, sgr, weights=None):
    """Section 6.3: choose the quantifier from the weighted values g(.).

    Interpretation: the paper lists Case I first, but every input that meets
    Case II's conditions also meets Case I's, so Case II could never apply.
    The more specific cases (II, then III) are therefore tested first.
    weights: importance labels (default Table 5).
    Returns (quantifier, case_description).
    """
    w = weights or MAIN_FACTOR_WEIGHTS
    g_dis = min(LABEL_INDEX[w["DIS"]], LABEL_INDEX[dis])
    g_vrs = min(LABEL_INDEX[w["VRS"]], LABEL_INDEX[vrs])
    g_sg = min(LABEL_INDEX[w["SGR"]], LABEL_INDEX[sgr])
    M, H, Lo = LABEL_INDEX["Medium"], LABEL_INDEX["High"], LABEL_INDEX["Low"]

    if g_dis == H and g_vrs in (M, Lo) and g_sg == M:
        return "At least half", "Case II: g(DIS) = High, g(VRS) is Medium or Low, g(SGR) = Medium"
    if g_dis <= Lo and g_vrs <= Lo:
        return "Most", "Case III: g(DIS) and g(VRS) are both Low or below"
    if g_dis >= neg(g_vrs):
        return "Mean", "Case I: g(DIS) >= Neg(g(VRS))"
    return "At least half", "Case I (otherwise): g(DIS) < Neg(g(VRS))"


MLIOWA_ALPHA = 1  # Section 7: alpha = 1


def mliowa_inducing_values(importances, alpha=MLIOWA_ALPHA):
    """Order-inducing values u_i = (sup_i + ind(I_i)) / 2 (Definition 5).

    Interpretation: Definition 5 prints |ind(I_i) - ind(I_j)| < alpha, but the
    paper's own Table 8 (sup = 3, 3, 2, 4 for VH, VH, M, H with alpha = 1) is
    only reproduced with <=, so <= is used.
    """
    idx = [LABEL_INDEX[i] for i in importances]
    sups = [sum(1 for j in idx if abs(i - j) <= alpha) for i in idx]
    return sups, [(s + i) / 2 for s, i in zip(sups, idx)]


def mliowa(pairs, quantifier="Most", alpha=MLIOWA_ALPHA):
    """Weighted majority guided linguistic IOWA operator (Definition 5).

    pairs: list of (importance_label, value_label).
    Follows the paper's worked example (Section 7): each value is weighted by
    Q(u_i / n) / sum_j Q(u_j / n) and the weighted mean of the label indices is
    rounded to the nearest label. Values are not MIN-transformed in Model III.
    Returns (result, details).
    """
    n = len(pairs)
    sups, u = mliowa_inducing_values([w for w, _ in pairs], alpha)
    params = QUANTIFIERS[quantifier]
    if params is None:
        q = [1.0] * n
    else:
        q = [quantifier_q(ui / n, *params) for ui in u]
    total = sum(q)
    weights = [x / total for x in q] if total > 0 else [1.0 / n] * n
    value = sum(w * LABEL_INDEX[a] for w, (_, a) in zip(weights, pairs))
    k = min(T, max(0, round_half_up(value)))
    return LABELS[k], {"sup": sups, "u": u, "weights": weights, "value": value}


MODEL_NAMES = {
    "I": "Model I — LOWA (equal importance)",
    "II": "Model II — LWA (expert weights)",
    "III": "Model III — weighted MLIOWA",
}


def aggregate(dis, vrs, sgr, ha, nmd, model="II", model3_quantifier="At least half",
              weights=None, mis_weights=None):
    """Main aggregation (Sections 5-7) from the five factor labels.

    weights / mis_weights: importance labels for DIS, VRS, SGR, MIS and for HA,
    NMD (default Table 5). Used by Models II and III; Model I ignores them.
    Returns a dict with the risk and every step.
    """
    w = weights or MAIN_FACTOR_WEIGHTS
    mw = mis_weights or MIS_SUB_WEIGHTS
    out = {"model": model, "weights": dict(w), "mis_weights": dict(mw)}

    if model == "III":
        # Section 7: MIS by weighted MLIOWA with "Most", then the main factors
        mis, mis_d = mliowa([(mw["HA"], ha), (mw["NMD"], nmd)], "Most")
        main = [dis, vrs, sgr, mis]
        risk, main_d = mliowa(list(zip([w[k] for k in ("DIS", "VRS", "SGR", "MIS")], main)),
                              model3_quantifier)
        out.update(
            risk=risk,
            main_factors=dict(zip(["DIS", "VRS", "SGR", "MIS"], main)),
            quantifier=model3_quantifier,
            quantifier_weights=main_d["weights"],
            case=f"Model III uses the {model3_quantifier} quantifier",
            mis_transformed=[ha, nmd],
            main_transformed=main,
            mliowa=main_d,
            mis_mliowa=mis_d,
        )
        return out

    if model == "I":
        # Section 5.2: MIS and the main factors by LOWA with "Mean"
        mis = lowa([ha, nmd], "Mean")
        main = [dis, vrs, sgr, mis]
        quantifier, case = "Mean", "Model I uses the Mean quantifier"
        risk = lowa(main, quantifier)
        out.update(mis_transformed=[ha, nmd], main_transformed=main)
    else:
        # Section 6.3: MIS by LWA (HA: High, NMD: Medium) with "Mean"
        mis, mis_t = lwa_min([(mw["HA"], ha), (mw["NMD"], nmd)], "Mean")
        main = [dis, vrs, sgr, mis]
        quantifier, case = model2_quantifier(dis, vrs, sgr, w)
        pairs = list(zip([w[k] for k in ("DIS", "VRS", "SGR", "MIS")], main))
        risk, main_t = lwa_min(pairs, quantifier)
        out.update(mis_transformed=mis_t, main_transformed=main_t)

    out.update(
        risk=risk,
        main_factors=dict(zip(["DIS", "VRS", "SGR", "MIS"], main)),
        quantifier=quantifier,
        quantifier_weights=quantifier_weights(4, quantifier),
        case=case,
    )
    return out


def monotone_model2(dis, vrs, sgr, ha, nmd, weights=None, mis_weights=None):
    """Extension: Model II made monotone in DIS and VRS (precautionary).

    Model II picks its quantifier from DIS and VRS (Section 6.3), so raising
    either can switch to a quantifier that lowers the risk. The smallest
    monotone result at or above the model's is the highest risk over all DIS
    and VRS levels at or below the given ones. Models I and III, and Model II
    in SGR, HA and NMD, are already monotone, so nothing else changes.
    Returns (steps of the point used, (dis, vrs) of that point).
    """
    best = None
    for d in range(LABEL_INDEX[dis], -1, -1):
        for v in range(LABEL_INDEX[vrs], -1, -1):
            st = aggregate(LABELS[d], LABELS[v], sgr, ha, nmd, "II", weights=weights,
                           mis_weights=mis_weights)
            if best is None or LABEL_INDEX[st["risk"]] > LABEL_INDEX[best[0]["risk"]]:
                best = (st, (LABELS[d], LABELS[v]))
    return best


def assess(sf, asr, via, ldd, vrs, sgr, ha, nmd, model="II", p=DEFAULT_HAMACHER_P,
           model3_quantifier="At least half", monotone=False, weights=None, mis_weights=None):
    """Run the full pipeline. Returns a dict with the result and every step.

    model3_quantifier: "At least half" (the paper's preferred choice for
    Model III, Section 7.1) or "Most".
    monotone (extension): apply the monotone corrections to the dispersal
    sub-model and to Model II; see monotone_dispersal_point() and
    monotone_model2(). steps["monotone"] records what changed.
    weights / mis_weights (extension): importance labels other than Table 5.
    """
    disp = compute_dispersal(sf, asr, via, ldd, p, monotone=monotone)
    dis = disp["label"]
    steps = {"dispersal": disp, "model": model, "hamacher_p": p}
    agg = aggregate(dis, vrs, sgr, ha, nmd, model, model3_quantifier, weights, mis_weights)
    steps.update(agg)
    steps["monotone"] = None
    if monotone:
        info = {"dispersal_from": disp["monotone_from"], "risk_original": agg["risk"], "levels_from": None,
                "risk_paper": agg["risk"]}
        if disp["monotone_from"]:
            info["risk_paper"] = aggregate(disp["label_original"], vrs, sgr, ha, nmd, model, model3_quantifier,
                                           weights, mis_weights)["risk"]
        if model == "II":
            best, (d, v) = monotone_model2(dis, vrs, sgr, ha, nmd, weights, mis_weights)
            if LABEL_INDEX[best["risk"]] > LABEL_INDEX[agg["risk"]]:
                info["levels_from"] = {"DIS": d, "VRS": v, "quantifier": best["quantifier"]}
                steps["risk"] = best["risk"]
        steps["monotone"] = info
    tt_steps = steps
    if steps["monotone"] and steps["monotone"]["levels_from"]:
        lf = steps["monotone"]["levels_from"]
        tt_steps = {**steps, "quantifier": lf["quantifier"],
                    "main_factors": {**steps["main_factors"], "DIS": lf["DIS"], "VRS": lf["VRS"]}}
    steps["two_tuple"] = _two_tuple(tt_steps, ha, nmd)
    return steps


# ---------------------------------------------------------------------------
# Extension (not in the paper): 2-tuple linguistic representation
# ---------------------------------------------------------------------------
def delta(beta):
    """Herrera & Martinez (2000) translation: beta in [0, T] -> (label, alpha).

    alpha in [-0.5, 0.5) says how far the value sits from the label.
    """
    beta = min(float(T), max(0.0, beta))
    i = min(T, round_half_up(beta))
    return LABELS[i], beta - i


def format_two_tuple(label, alpha):
    return label if abs(alpha) < 0.005 else f"{label} ({alpha:+.2f})"


def _owa(values, weights):
    return sum(w * v for w, v in zip(weights, sorted(values, reverse=True)))


def _two_tuple(steps, ha, nmd):
    """Same model, but values stay numeric until the end (rounded only once).

    The symbolic operators of the paper round to a label at every pairwise step,
    so different inputs can collapse onto the same label. Carrying the value as
    a number and translating it once with delta() keeps that lost precision.
    The dispersal level is taken as its label index, as in the paper.
    """
    idx = LABEL_INDEX
    mf = steps["main_factors"]
    dis, vrs, sgr = idx[mf["DIS"]], idx[mf["VRS"]], idx[mf["SGR"]]
    h, n = idx[ha], idx[nmd]
    model = steps["model"]
    if model == "I":
        mis_b = (h + n) / 2
        beta = (dis + vrs + sgr + mis_b) / 4
    elif model == "II":
        w = {k: idx[v] for k, v in steps.get("weights", MAIN_FACTOR_WEIGHTS).items()}
        mw = steps.get("mis_weights", MIS_SUB_WEIGHTS)
        mis_b = (min(idx[mw["HA"]], h) + min(idx[mw["NMD"]], n)) / 2
        values = [min(w["DIS"], dis), min(w["VRS"], vrs), min(w["SGR"], sgr), min(w["MIS"], mis_b)]
        beta = _owa(values, quantifier_weights(4, steps["quantifier"]))
    else:
        mis_b = steps["mis_mliowa"]["value"]
        beta = sum(wt * v for wt, v in zip(steps["mliowa"]["weights"], [dis, vrs, sgr, mis_b]))
    label, alpha = delta(beta)
    return {"label": label, "alpha": alpha, "beta": beta, "text": format_two_tuple(label, alpha)}


# ---------------------------------------------------------------------------
# Extension (not in the paper): combining several experts' ratings
# ---------------------------------------------------------------------------
def combine_experts(ratings, quantifier="Mean"):
    """Combine several experts' labels for one factor with the LOWA operator.

    Interpretation: the paper gathered weights from a group of experts but does
    not say how to combine several experts' factor ratings. LOWA is the operator
    the paper uses for unweighted linguistic information (Herrera &
    Herrera-Viedma's group decision approach), so it is used here.
    """
    ratings = [r for r in ratings if r]
    if not ratings:
        raise ValueError("no ratings to combine")
    return lowa(ratings, quantifier)
