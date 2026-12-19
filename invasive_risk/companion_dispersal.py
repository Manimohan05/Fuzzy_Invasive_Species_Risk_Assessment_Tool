"""Second dispersal model, from the same authors' companion paper.

Peiris, Chakraverty, Perera & Ranwala (2017), "Novel fuzzy based model on
analysis of invasiveness due to dispersal related traits of plants", Annals of
Fuzzy Mathematics and Informatics 13(3), 393-401.

It uses the same four traits and membership functions as the main paper's
sub-model, but adds them up with importance weights from a fuzzy analytic
hierarchy process (Eqs. 2.15-2.17), so one extreme trait cannot decide the
result alone. An extension here: it never changes the risk level.
"""

from .fuzzy_model import numeric_to_label, ua_sf, ub_asr, uc_via, ud_ldd

TRAITS = ("SF", "ASR", "VIA", "LDD")

# Table 2: importance weights by each method
WEIGHTS = {
    "Chang": (0.2884, 0.2785, 0.2504, 0.1827),
    "Buckley": (0.23924, 0.26698, 0.29315, 0.20062),
}
EXPONENTS = {
    "I": (1 / 2, 1 / 2, 1 / 12.5, 1 / 3),   # Eq. 2.16
    "II": (1 / 2, 1 / 10, 1 / 120, 1 / 3),  # Eq. 2.17
}


def category(asr, via_months):
    """Category I: ASR <= 20000 and VIA <= 3 years. Category II: the rest."""
    return "I" if asr <= 20000 and via_months <= 36 else "II"


def companion_dispersal(sf, asr, via_months, ldd):
    """Scores from 0 to 100 by both weighting methods, and the level of each.

    Interpretation: the paper says the memberships in its formula are those of
    the complement, so 1 - U (rising with risk) is used. Only this reading
    gives scores like its Tables 3 and 4. The levels use Definition 2 of the
    main paper; the companion paper reports scores only.
    """
    cat = category(asr, via_months)
    risk = [1 - u for u in (ua_sf(sf), ub_asr(asr), uc_via(via_months), ud_ldd(ldd))]
    terms = [r ** e for r, e in zip(risk, EXPONENTS[cat])]
    out = {"category": cat, "terms": dict(zip(TRAITS, terms)), "scores": {}, "levels": {}}
    for method, weights in WEIGHTS.items():
        score = sum(w * t for w, t in zip(weights, terms))
        out["scores"][method] = 100 * score
        out["levels"][method] = numeric_to_label(min(1.0, max(0.0, score)))
    return out
