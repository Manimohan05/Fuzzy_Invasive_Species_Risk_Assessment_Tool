"""How well the tool reproduces the paper, and how it does on other plants.

1. paper_fit(): the paper publishes each species' dispersal level and six model
   results, but not its VRS, SGR, HA and NMD ratings. So every possible set of
   ratings is tried: if none gives the published results, the tool and the paper
   disagree. A fit shows the two are consistent, not that the ratings are known.
2. new_plant_test(): plants that are not in the paper, with inputs taken from
   published Hawaii-Pacific weed risk assessments, compared with whether the
   same assessments record them as weeds elsewhere.
"""

import csv
import itertools
import random
from pathlib import Path

import numpy as np

from .companion_dispersal import companion_dispersal
from .fuzzy_model import (LABEL_INDEX, LABELS, MAIN_FACTOR_WEIGHTS, MIS_SUB_WEIGHTS, _two_tuple,
                          aggregate, assess, compute_dispersal, lowa)
from .paper_data import PUBLISHED_RESULTS

NEW_PLANTS = Path(__file__).resolve().parent.parent / "data" / "new_plants.csv"
_SHORT = dict(zip(("U", "VL", "L", "M", "H", "VH", "EH"), LABELS))


def published_levels(codes):
    """'M H ...' -> ['Medium', 'High', ...]"""
    return [_SHORT[c] for c in codes.split()]


def _distinct_mis_ratings():
    """One (HA, NMD) pair for each distinct effect on MIS in the three models.

    HA and NMD act only through MIS, so pairs with the same MIS everywhere give
    the same results, and one of them is enough.
    """
    seen = {}
    for ha, nmd in itertools.product(LABELS, repeat=2):
        key = (lowa([ha, nmd], "Mean"),) + tuple(
            aggregate("Low", "Low", "Low", ha, nmd, m)["main_factors"]["MIS"] for m in ("II", "III"))
        seen.setdefault(key, (ha, nmd))
    return list(seen.values())


def model_outputs(dis, vrs, sgr, ha, nmd):
    """The six results the paper reports, in the order of its tables."""
    main = [dis, vrs, sgr, lowa([ha, nmd], "Mean")]
    return (lowa(main, "Mean"), lowa(main, "Most"), lowa(main, "At least half"),
            aggregate(dis, vrs, sgr, ha, nmd, "II")["risk"],
            aggregate(dis, vrs, sgr, ha, nmd, "III", "Most")["risk"],
            aggregate(dis, vrs, sgr, ha, nmd, "III", "At least half")["risk"])


def paper_fit():
    """One row per published species: which published results can be reproduced."""
    by_dis = {}
    mis_ratings = _distinct_mis_ratings()
    rows = []
    for i, (name, codes, _, _) in enumerate(PUBLISHED_RESULTS):
        levels = published_levels(codes)
        dis, target = levels[0], tuple(levels[2:8])
        if dis not in by_dis:
            by_dis[dis] = {model_outputs(dis, vrs, sgr, *r) for vrs in LABELS
                           for sgr in LABELS for r in mis_ratings}
        outs = by_dis[dis]
        rows.append({
            "Species": name,
            "Set": "Test" if i < 27 else "Validation",
            "Model I": any(o[:3] == target[:3] for o in outs),
            "Model II": any(o[3] == target[3] for o in outs),
            "Model III": any(o[4:] == target[4:] for o in outs),
            "Models I and II": any(o[:4] == target[:4] for o in outs),
            "All models": target in outs,
            "Results reproduced (of 6)": max(sum(a == b for a, b in zip(o, target)) for o in outs),
        })
    return rows


def auc(scores, positive):
    """Chance that a random positive scores above a random negative (ties count half)."""
    return float(_wins(scores, positive).mean())


def _wins(scores, positive):
    """Matrix of 1 (positive higher), 0.5 (tie) or 0, positives by negatives."""
    s, p = np.asarray(scores, float), np.asarray(positive, bool)
    pos, neg = s[p][:, None], s[~p][None, :]
    return (pos > neg) + 0.5 * (pos == neg)


def _auc_interval(scores, positive, draws=2000, seed=1):
    rng = np.random.default_rng(seed)
    wins = _wins(scores, positive)
    n, m = wins.shape
    vals = [wins[rng.integers(n, size=n)][:, rng.integers(m, size=m)].mean() for _ in range(draws)]
    return tuple(float(x) for x in np.quantile(vals, (0.025, 0.975)))


def load_new_plants():
    with open(NEW_PLANTS, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("sf", "asr", "via", "ldd"):
            r[k] = float(r[k])
        r["weed"] = r["weed_elsewhere"] == "yes"
    return rows


def new_plant_test():
    """AUC of each model on the new plants, and the risk levels given to each group."""
    plants = load_new_plants()
    keys = ("sf", "asr", "via", "ldd", "vrs", "sgr", "ha", "nmd")
    weed = [p["weed"] for p in plants]
    scores, graded, levels = {}, {}, {}
    for m in ("I", "II", "III"):
        runs = [assess(*(p[k] for k in keys), model=m) for p in plants]
        risk = [r["risk"] for r in runs]
        scores[f"Model {m}"] = [LABEL_INDEX[r] for r in risk]
        graded[f"Model {m}, graded (2-tuple value)"] = [r["two_tuple"]["beta"] for r in runs]
        levels[m] = {g: {lab: sum(1 for r, w in zip(risk, weed) if r == lab and w == g) for lab in LABELS}
                     for g in (True, False)}
    scores["Model II, monotone correction"] = [
        LABEL_INDEX[assess(*(p[k] for k in keys), model="II", monotone=True)["risk"]] for p in plants]
    scores.update(graded)
    scores["Dispersal only, companion paper"] = [
        companion_dispersal(*(p[k] for k in keys[:4]))["scores"]["Chang"] for p in plants]
    summary = []
    for name, sc in scores.items():
        lo, hi = _auc_interval(sc, weed)
        summary.append({"Method": name, "AUC": round(auc(sc, weed), 2), "95% interval": f"{lo:.2f} to {hi:.2f}"})
    return {"n": len(plants), "weeds": sum(weed), "summary": summary, "levels": levels}


# ---------------------------------------------------------------------------
# Can the experts' importance weights be improved from data?
# ---------------------------------------------------------------------------
WEIGHT_KEYS = ("DIS", "VRS", "SGR", "MIS", "HA", "NMD")
EXPERT_WEIGHTS = {**MAIN_FACTOR_WEIGHTS, **MIS_SUB_WEIGHTS}


def _graded_scores(plants, w6, model):
    main = {k: w6[k] for k in WEIGHT_KEYS[:4]}
    mis = {k: w6[k] for k in WEIGHT_KEYS[4:]}
    out = []
    for p in plants:
        st = aggregate(p["dis"], p["vrs"], p["sgr"], p["ha"], p["nmd"], model, weights=main, mis_weights=mis)
        out.append(_two_tuple(st, p["ha"], p["nmd"])["beta"])
    return out


def fit_weights_auc(plants, model="III", sweeps=4):
    """Coordinate descent on the six importance labels, maximising the AUC of
    the graded (2-tuple) result. Starts from the experts' weights (Table 5) and
    keeps a change only if it strictly improves the fit."""
    weed = [p["weed"] for p in plants]
    w = dict(EXPERT_WEIGHTS)
    best = auc(_graded_scores(plants, w, model), weed)
    for _ in range(sweeps):
        improved = False
        for key in WEIGHT_KEYS:
            for lab in LABELS:
                if lab == w[key]:
                    continue
                trial = {**w, key: lab}
                a = auc(_graded_scores(plants, trial, model), weed)
                if a > best + 1e-9:
                    best, w, improved = a, trial, True
        if not improved:
            break
    return w, best


def weight_recalibration_test(model="III", folds=5, repeats=3):
    """Experts' weights against weights fitted to the new plants.

    The fitted weights are judged only on plants they were not fitted to
    (k-fold cross-validation, repeated with different splits), so the
    comparison is fair. Returns the AUCs and the weights fitted on all plants.
    """
    plants = load_new_plants()
    for p in plants:
        p["dis"] = compute_dispersal(p["sf"], p["asr"], p["via"], p["ldd"])["label"]
    weed = [p["weed"] for p in plants]
    held_out = []
    for rep in range(repeats):
        order = list(range(len(plants)))
        random.Random(rep).shuffle(order)
        oof = [0.0] * len(plants)
        for f in range(folds):
            test = set(order[f::folds])
            w, _ = fit_weights_auc([plants[i] for i in order if i not in test], model)
            for i, s in zip(sorted(test), _graded_scores([plants[i] for i in sorted(test)], w, model)):
                oof[i] = s
        held_out.append(auc(oof, weed))
    fitted, fitted_auc = fit_weights_auc(plants, model)
    return {
        "model": model,
        "experts": auc(_graded_scores(plants, EXPERT_WEIGHTS, model), weed),
        "held_out": held_out,
        "fitted_all": fitted_auc,
        "weights": [{"Weight": k, "Experts (Table 5)": EXPERT_WEIGHTS[k], "Fitted to all plants": fitted[k]}
                    for k in WEIGHT_KEYS],
    }
