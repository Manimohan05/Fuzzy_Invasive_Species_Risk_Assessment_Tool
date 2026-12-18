"""Research extensions (not in the paper).

- model_consistency: is the risk monotone in every input? (It is not, in the
  paper's dispersal categories and in Model II's quantifier choice.)
- management_options: the smallest change in the controllable factors (human
  activity, disturbance) that lowers the risk.
- global_sensitivity: Sobol indices over the whole input space.
- calibrate: fit the importance weights to known risk levels, with
  cross-validation against the experts' Table 5 weights.
- expert_envelope: the range spanned by several experts' ratings (hesitant
  fuzzy linguistic term set), for the disagreement interval.
- expert_type2: interval type-2 fuzzy set of several experts' ratings and
  its centroid interval (Karnik-Mendel), mapped back to labels.

No Streamlit dependency.
"""

import itertools
import math
import random

from .analysis import INPUT_NAMES, LINGUISTIC_KEYS, _read_batch, agreement, run, weighted_kappa
from .fuzzy_model import (
    DEFAULT_HAMACHER_P,
    LINGUISTIC_TFS,
    LABEL_INDEX,
    LABELS,
    MAIN_FACTOR_WEIGHTS,
    MIS_SUB_WEIGHTS,
    MODEL_NAMES,
    T,
    aggregate,
    compute_dispersal,
    numeric_to_label,
)

N_LEVELS = len(LABELS)


# ---------------------------------------------------------------------------
# 1. Consistency (monotonicity) check
# ---------------------------------------------------------------------------
# Grid for the dispersal traits: dense near the category boundaries
SCAN_GRID = {
    "sf": [1, 5, 10, 20, 50, 80, 100, 120, 150, 199, 200, 201, 250, 300, 500, 800, 1000, 1500],
    "asr": [10, 100, 1000, 5000, 10000, 19999, 20000, 20001, 50000, 99999, 100000, 100001, 1e6, 1e7],
    "via": [1, 3, 6, 12, 24, 60, 119, 120, 121, 200, 500, 1000],
    "ldd": [0, 1, 2, 3, 5, 7, 10],
}
_DISP_KEYS = ["sf", "asr", "via", "ldd"]


def dispersal_consistency(p=DEFAULT_HAMACHER_P, monotone=False):
    """Scan each dispersal trait upwards, with the others on a grid.

    Counts the steps where the dispersal score falls although the trait rose,
    and the steps where the dispersal level (label) falls. Returns one row per
    trait with the largest fall found.
    """
    cache = {}

    def disp(point):
        if point not in cache:
            cache[point] = compute_dispersal(*point, p=p, monotone=monotone)
        return cache[point]

    rows = []
    for i, key in enumerate(_DISP_KEYS):
        others = [SCAN_GRID[k] for k in _DISP_KEYS if k != key]
        steps = falls = label_falls = 0
        worst = None
        where = {}
        for combo in itertools.product(*others):
            prev = None
            for v in SCAN_GRID[key]:
                point = list(combo)
                point.insert(i, v)
                d = disp(tuple(point))
                if prev is not None:
                    steps += 1
                    if d["score"] < prev[0]["score"] - 1e-9:
                        falls += 1
                        where[(prev[1], v)] = where.get((prev[1], v), 0) + 1
                        if LABEL_INDEX[d["label"]] < LABEL_INDEX[prev[0]["label"]]:
                            label_falls += 1
                        drop = prev[0]["score"] - d["score"]
                        if worst is None or drop > worst["drop"]:
                            worst = {"drop": drop, "point": tuple(point), "from": prev[1],
                                     "before": prev[0]["label"], "after": d["label"]}
                prev = (d, v)
        boundary = ", ".join(f"{a:g} → {b:g}" for (a, b), _ in sorted(where.items(), key=lambda x: -x[1]))
        example = ""
        if worst:
            pt = dict(zip(_DISP_KEYS, worst["point"]))
            ctx = ", ".join(f"{k.upper()} {pt[k]:g}" for k in _DISP_KEYS if k != key)
            example = (f"{key.upper()} {worst['from']:g} → {pt[key]:g} (with {ctx}): "
                       f"{worst['before']} → {worst['after']}")
        rows.append({
            "Trait": INPUT_NAMES[key],
            "Steps tested": steps,
            "Score falls": falls,
            "Level falls": label_falls,
            "Where": boundary or "—",
            "Largest fall": example or "—",
        })
    return rows


def risk_table(model="II", model3_quantifier="At least half", monotone=False, weights=None):
    """Risk index for every combination of the five factor levels.

    Returns a dict {(dis, vrs, sgr, ha, nmd) index tuple: risk index}. With
    monotone=True and Model II, each entry is the maximum over lower DIS and
    VRS levels, which is what fuzzy_model.monotone_model2 returns.
    """
    table = {}
    for combo in itertools.product(range(N_LEVELS), repeat=5):
        r = aggregate(*(LABELS[i] for i in combo), model=model,
                      model3_quantifier=model3_quantifier, weights=weights)
        table[combo] = LABEL_INDEX[r["risk"]]
    if monotone and model == "II":
        # running maximum along DIS, then along VRS
        for d in range(1, N_LEVELS):
            for rest in itertools.product(range(N_LEVELS), repeat=4):
                key = (d,) + rest
                table[key] = max(table[key], table[(d - 1,) + rest])
        for v in range(1, N_LEVELS):
            for d, s, h, n in itertools.product(range(N_LEVELS), repeat=4):
                key = (d, v, s, h, n)
                table[key] = max(table[key], table[(d, v - 1, s, h, n)])
    return table


_FACTOR_NAMES = ["Dispersal level (DIS)", INPUT_NAMES["vrs"], INPUT_NAMES["sgr"],
                 INPUT_NAMES["ha"], INPUT_NAMES["nmd"]]


def aggregation_consistency(model="II", model3_quantifier="At least half", monotone=False):
    """Raise each factor by one level, for every combination of the others.

    Returns one row per factor: how often the risk falls, by how much at most,
    and an example.
    """
    table = risk_table(model, model3_quantifier, monotone)
    rows = []
    for i, name in enumerate(_FACTOR_NAMES):
        steps = falls = max_drop = 0
        example = None
        for combo, r in table.items():
            if combo[i] == T:
                continue
            up = list(combo)
            up[i] += 1
            r2 = table[tuple(up)]
            steps += 1
            if r2 < r:
                falls += 1
                if r - r2 > max_drop:
                    max_drop = r - r2
                    others = ", ".join(f"{n.split('(')[-1].rstrip(')')} {LABELS[c]}"
                                       for j, (n, c) in enumerate(zip(_FACTOR_NAMES, combo)) if j != i)
                    example = (f"{LABELS[combo[i]]} → {LABELS[up[i]]} (with {others}): "
                               f"{LABELS[r]} → {LABELS[r2]}")
        rows.append({
            "Factor raised one level": name,
            "Steps tested": steps,
            "Risk falls": falls,
            "Share": f"{falls / steps:.1%}",
            "Largest fall (levels)": max_drop,
            "Example": example or "—",
        })
    return rows


def model_consistency(p=DEFAULT_HAMACHER_P, monotone=False):
    """Both checks for all models. Returns {"dispersal": rows, "models": {name: rows}}."""
    models = {}
    for model, q3 in (("I", "At least half"), ("II", "At least half"), ("III", "At least half"), ("III", "Most")):
        name = MODEL_NAMES[model] + (f" ({q3})" if model == "III" else "")
        models[name] = aggregation_consistency(model, q3, monotone)
    return {"dispersal": dispersal_consistency(p, monotone), "models": models}


# ---------------------------------------------------------------------------
# 2. Management options
# ---------------------------------------------------------------------------
CONTROLLABLE = ["ha", "nmd"]  # human activities and disturbances can be managed


def _sentence(text):
    return text[:1].upper() + text[1:]


def management_options(inputs, model, p=DEFAULT_HAMACHER_P, model3_quantifier="At least half",
                       monotone=False):
    """Smallest reductions of HA and NMD that reach each lower risk level.

    The species' own traits (dispersal, VRS, SGR) cannot be managed, but the
    human activities that spread it and the disturbances it exploits can.
    Returns {"current", "options": rows, "if_worse": risk if both rise one level}.
    """
    base = run(inputs, model, p, model3_quantifier, monotone)["risk"]
    hi = {k: LABEL_INDEX[inputs[k]] for k in CONTROLLABLE}
    best = {}
    for h in range(hi["ha"], -1, -1):
        for n in range(hi["nmd"], -1, -1):
            if (h, n) == (hi["ha"], hi["nmd"]):
                continue
            r = run({**inputs, "ha": LABELS[h], "nmd": LABELS[n]}, model, p, model3_quantifier, monotone)["risk"]
            ri = LABEL_INDEX[r]
            if ri >= LABEL_INDEX[base]:
                continue
            cost = (hi["ha"] - h) + (hi["nmd"] - n)
            changed = (h != hi["ha"]) + (n != hi["nmd"])
            key = (cost, changed)
            if ri not in best or key < best[ri][0]:
                best[ri] = (key, h, n)
    options = []
    for ri in sorted(best, reverse=True):
        _, h, n = best[ri]
        parts = []
        if h != hi["ha"]:
            parts.append(f"human activity {inputs['ha']} → {LABELS[h]}")
        if n != hi["nmd"]:
            parts.append(f"disturbance {inputs['nmd']} → {LABELS[n]}")
        options.append({"Risk level": LABELS[ri], "Smallest change": _sentence("; ".join(parts)),
                        "Levels reduced": best[ri][0][0]})
    worse = {k: LABELS[min(T, hi[k] + 1)] for k in CONTROLLABLE}
    if_worse = run({**inputs, **worse}, model, p, model3_quantifier, monotone)["risk"]
    return {"current": base, "options": options, "if_worse": if_worse, "worse_inputs": worse}


# ---------------------------------------------------------------------------
# 3. Global sensitivity (Sobol indices)
# ---------------------------------------------------------------------------
SOBOL_KEYS = ["sf", "asr", "via", "ldd", "vrs", "sgr", "ha", "nmd"]
GLOBAL_RANGES = {"sf": (1, 2000), "asr": (10, 1e7), "via": (1, 1000), "ldd": (0, 10)}


def _sampler(around):
    """Map u in [0, 1] to an input value, over the whole range or near 'around'."""
    def f(key, u):
        if key in ("vrs", "sgr", "ha", "nmd"):
            if around is None:
                return LABELS[min(T, int(u * N_LEVELS))]
            c = LABEL_INDEX[around[key]]
            lo, hi = max(0, c - 1), min(T, c + 1)
            return LABELS[min(hi, lo + int(u * (hi - lo + 1)))]
        if key == "ldd":
            lo, hi = (0, 10) if around is None else (max(0, around["ldd"] - 2), min(10, around["ldd"] + 2))
            return lo + u * (hi - lo)
        if around is None:
            lo, hi = GLOBAL_RANGES[key]
        else:
            v = max(around[key], 1e-6)
            lo, hi = v / 2, v * 2
        return math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo)))  # log-uniform
    return f


def global_sensitivity(model="II", p=DEFAULT_HAMACHER_P, model3_quantifier="At least half",
                       monotone=False, n=2048, around=None, seed=1, n_boot=200):
    """Sobol first-order (S1) and total (ST) indices of the risk level.

    Inputs are sampled independently: SF, ASR and VIA log-uniform, LDD
    uniform, the four ratings uniform over the seven levels. With 'around'
    (an inputs dict) the ranges are a factor of two either side of the
    numeric values, +/-2 for LDD and one level either side for the ratings.
    Estimators: Saltelli (2010) for S1, Jansen (1999) for ST; 95% intervals
    by bootstrap. Cost: n * (k + 2) model runs.
    Returns (rows, info) or (None, message) if the risk never changes.
    """
    rng = random.Random(seed)
    k = len(SOBOL_KEYS)
    sample = _sampler(around)
    A = [[rng.random() for _ in range(k)] for _ in range(n)]
    B = [[rng.random() for _ in range(k)] for _ in range(n)]

    def f(row):
        inputs = {key: sample(key, u) for key, u in zip(SOBOL_KEYS, row)}
        return LABEL_INDEX[run(inputs, model, p, model3_quantifier, monotone)["risk"]]

    fA = [f(r) for r in A]
    fB = [f(r) for r in B]
    fAB = []
    for i in range(k):
        fAB.append([f(a[:i] + [b[i]] + a[i + 1:]) for a, b in zip(A, B)])

    def indices(idx):
        ya = [fA[j] for j in idx]
        yb = [fB[j] for j in idx]
        allv = ya + yb
        mean = sum(allv) / len(allv)
        var = sum((y - mean) ** 2 for y in allv) / len(allv)
        if var == 0:
            return None
        out = []
        for i in range(k):
            yab = [fAB[i][j] for j in idx]
            s1 = sum(b * (ab - a) for a, b, ab in zip(ya, yb, yab)) / len(idx) / var
            st = sum((a - ab) ** 2 for a, ab in zip(ya, yab)) / (2 * len(idx)) / var
            out.append((s1, st))
        return out, var

    full = indices(range(n))
    if full is None:
        return None, "The risk level is the same for every sampled input, so there is nothing to apportion."
    est, var = full
    boots = []
    for _ in range(n_boot):
        res = indices([rng.randrange(n) for _ in range(n)])
        if res:
            boots.append(res[0])

    def ci(i, j):
        vals = sorted(b[i][j] for b in boots)
        if len(vals) < 10:
            return None
        return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

    rows = []
    for i, key in enumerate(SOBOL_KEYS):
        c1, ct = ci(i, 0), ci(i, 1)
        rows.append({
            "Input": INPUT_NAMES[key],
            "key": key,
            "First-order S1": round(est[i][0], 3),
            "S1 95% interval": f"{c1[0]:.2f} to {c1[1]:.2f}" if c1 else "",
            "Total effect ST": round(est[i][1], 3),
            "ST 95% interval": f"{ct[0]:.2f} to {ct[1]:.2f}" if ct else "",
        })
    mean = sum(fA + fB) / (2 * n)
    return rows, {"runs": n * (k + 2), "variance": var, "mean_level": mean,
                  "sum_s1": sum(e[0] for e in est)}


# ---------------------------------------------------------------------------
# 4. Calibration of the importance weights
# ---------------------------------------------------------------------------
WEIGHT_KEYS = ["DIS", "VRS", "SGR", "MIS", "HA", "NMD"]


def _split(w6):
    main = {k: w6[k] for k in ("DIS", "VRS", "SGR", "MIS")}
    return main, {"HA": w6["HA"], "NMD": w6["NMD"]}


def _predict(cases, w6, model):
    main, mis = _split(w6)
    return [aggregate(c["dis"], c["vrs"], c["sgr"], c["ha"], c["nmd"], model,
                      weights=main, mis_weights=mis)["risk"] for c in cases]


def _loss(cases, w6, model):
    preds = _predict(cases, w6, model)
    diffs = [abs(LABEL_INDEX[a] - LABEL_INDEX[c["nra"]]) for a, c in zip(preds, cases)]
    return (sum(diffs) / len(diffs), -sum(d == 0 for d in diffs))


def fit_weights(cases, model="II", start=None, max_sweeps=8):
    """Coordinate descent on the six importance labels (MAE, then exact matches).

    Starts from Table 5 and changes one weight at a time, keeping a change only
    if it strictly improves the fit, so ties keep the experts' weights.
    """
    w = dict(start or {**MAIN_FACTOR_WEIGHTS, **MIS_SUB_WEIGHTS})
    best = _loss(cases, w, model)
    for _ in range(max_sweeps):
        improved = False
        for key in WEIGHT_KEYS:
            for lab in LABELS:
                if lab == w[key]:
                    continue
                trial = {**w, key: lab}
                loss = _loss(cases, trial, model)
                if loss < best:
                    best, w, improved = loss, trial, True
        if not improved:
            break
    return w, best


def calibrate(csv_text, model="II", p=DEFAULT_HAMACHER_P, monotone=False, folds=5, seed=1):
    """Fit importance weights to the 'nra' levels of a batch CSV.

    Compares the experts' Table 5 weights with weights fitted by coordinate
    descent, both judged on species the fit did not see (k-fold
    cross-validation). Returns (report, problem).
    Note: the monotone correction is applied to the dispersal level only here.
    """
    if model not in ("II", "III"):
        return None, "Calibration applies to Models II and III (Model I has no weights)."
    records, has_nra, problem = _read_batch(csv_text)
    if problem:
        return None, problem
    if not has_nra:
        return None, "Add an 'nra' column with the known risk level of each species."
    cases = []
    for r in records:
        if r["errors"] or not r["nra"]:
            continue
        i = r["inputs"]
        dis = compute_dispersal(i["sf"], i["asr"], i["via"], i["ldd"], p, monotone=monotone)["label"]
        cases.append({"species": r["species"], "dis": dis, "vrs": i["vrs"], "sgr": i["sgr"],
                      "ha": i["ha"], "nmd": i["nmd"], "nra": r["nra"]})
    n = len(cases)
    if n < 8:
        return None, f"Calibration needs at least 8 species with valid inputs and a known level ({n} found)."

    expert = {**MAIN_FACTOR_WEIGHTS, **MIS_SUB_WEIGHTS}
    order = list(range(n))
    random.Random(seed).shuffle(order)
    k = min(folds, n)
    oof = [None] * n
    fold_weights = []
    for f in range(k):
        test = [order[j] for j in range(f, n, k)]
        train = [cases[j] for j in order if j not in test]
        w, _ = fit_weights(train, model)
        fold_weights.append(w)
        for j, pred in zip(test, _predict([cases[j] for j in test], w, model)):
            oof[j] = pred
    expert_preds = _predict(cases, expert, model)
    fitted_all, _ = fit_weights(cases, model)
    fitted_preds = _predict(cases, fitted_all, model)
    ref = [c["nra"] for c in cases]

    def summary(name, preds, note):
        a = agreement(list(zip(preds, ref)))
        kappa = weighted_kappa(list(zip(preds, ref)))
        return {"Weights": name, "Judged on": note,
                "Exact match": f"{a['exact']} of {n} ({a['exact'] / n:.0%})",
                "Within one level": f"{a['within_one']} of {n}",
                "Mean level difference": round(a["mean_abs_diff"], 2),
                "Weighted kappa": None if kappa is None else round(kappa, 2)}

    table = [
        summary("Experts (Table 5)", expert_preds, "all species (nothing fitted)"),
        summary("Fitted", oof, f"held-out species ({k}-fold cross-validation)"),
        summary("Fitted (all data)", fitted_preds, "the species it was fitted to (optimistic)"),
    ]
    weights_rows = [{"Weight": key, "Experts (Table 5)": expert[key], "Fitted on all data": fitted_all[key],
                     "Folds agreeing": f"{sum(w[key] == fitted_all[key] for w in fold_weights)} of {k}"}
                    for key in WEIGHT_KEYS]
    return {"n": n, "folds": k, "summary": table, "weights": weights_rows,
            "skipped": len(records) - n}, None


# ---------------------------------------------------------------------------
# 5. Several experts: the disagreement interval
# ---------------------------------------------------------------------------
def expert_envelope(experts):
    """Lowest and highest rating per factor across experts.

    In hesitant fuzzy linguistic terms (Rodriguez, Martinez & Herrera, 2012)
    this is the envelope of the experts' hesitant set. Returns
    {key: (low, high)} for factors where the experts disagree.
    """
    out = {}
    for key in LINGUISTIC_KEYS:
        vals = [r.get(key.upper()) for r in experts if r.get(key.upper())]
        if not vals:
            continue
        idx = sorted(LABEL_INDEX[v] for v in vals)
        if idx[0] != idx[-1]:
            out[key] = (LABELS[idx[0]], LABELS[idx[-1]])
    return out


# ---------------------------------------------------------------------------
# 6. Several experts: interval type-2 fuzzy set and its centroid
# ---------------------------------------------------------------------------
_GRID = [i / 1000 for i in range(1001)]


def label_membership(label, x):
    """Triangular membership of the paper's term set (Section 3)."""
    a, l, r = LINGUISTIC_TFS[label]
    if x == a:
        return 1.0
    if x < a:
        return max(0.0, 1 - (a - x) / l) if l else 0.0
    return max(0.0, 1 - (x - a) / r) if r else 0.0


def it2_from_labels(labels):
    """Interval type-2 set from several experts' labels.

    Each expert's label is a type-1 fuzzy set (its triangle). At each point the
    footprint of uncertainty spans the experts' mean membership plus or minus
    one standard deviation (clipped to [0, 1]). With two experts this is
    exactly their union and intersection (Mendel & John, 2002); with more, a
    level chosen by many experts narrows the band and a lone dissenter widens
    it less. Returns (upper, lower) on a grid over [0, 1].
    """
    mfs = [[label_membership(lab, x) for x in _GRID] for lab in labels]
    upper, lower = [], []
    for col in zip(*mfs):
        m = sum(col) / len(col)
        sd = math.sqrt(sum((v - m) ** 2 for v in col) / len(col))
        upper.append(min(1.0, m + sd))
        lower.append(max(0.0, m - sd))
    return upper, lower


def km_centroid(upper, lower, xs=_GRID):
    """Karnik-Mendel algorithm: centroid interval [c_l, c_r] of an IT2 set."""
    pts = [(x, lo, up) for x, lo, up in zip(xs, lower, upper) if up > 0]
    if not pts:
        raise ValueError("empty fuzzy set")
    x = [p[0] for p in pts]
    lo = [p[1] for p in pts]
    up = [p[2] for p in pts]

    def centroid(left):
        # left=True: upper memberships left of the switch point, lower right of it
        theta = [(u + w) / 2 for u, w in zip(up, lo)]
        c = sum(xi * t for xi, t in zip(x, theta)) / sum(theta)
        for _ in range(100):
            k = max(0, sum(1 for xi in x if xi <= c) - 1)
            if left:
                theta = up[:k + 1] + lo[k + 1:]
            else:
                theta = lo[:k + 1] + up[k + 1:]
            total = sum(theta)
            new = sum(xi * t for xi, t in zip(x, theta)) / total if total else c
            if abs(new - c) < 1e-9:
                break
            c = new
        return c

    return centroid(True), centroid(False)


def expert_type2(experts):
    """Per factor: the IT2 centroid interval of the experts' ratings and its labels.

    Returns {key: {"interval": (c_l, c_r), "labels": (low, high)}}. The labels
    come from the paper's own numeric-to-label rule (Definition 2). Unlike the
    envelope (lowest to highest rating), the centroid weighs how many experts
    chose each level, so a single dissenting expert widens it less.
    """
    out = {}
    for key in LINGUISTIC_KEYS:
        vals = [r.get(key.upper()) for r in experts if r.get(key.upper())]
        if not vals:
            continue
        cl, cr = km_centroid(*it2_from_labels(vals))
        lo, hi = numeric_to_label(cl), numeric_to_label(cr)
        if LABEL_INDEX[lo] > LABEL_INDEX[hi]:
            lo, hi = hi, lo
        out[key] = {"interval": (cl, cr), "labels": (lo, hi)}
    return out
