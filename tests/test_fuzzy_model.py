"""Tests against the worked examples in Peiris et al. (2017)."""

import itertools
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invasive_risk import fuzzy_model as fm  # noqa: E402


# --- Definition 2: numerical -> linguistic (paper example q = 0.62) ---------
def test_definition2_example_q_062():
    h = fm.label_distances(0.62)
    assert h["Medium"] == pytest.approx(0.0432, abs=1e-4)
    assert h["High"] == pytest.approx(0.0057, abs=1e-4)
    assert fm.numeric_to_label(0.62) == "High"


def test_g1_is_centre_of_gravity():
    g1, g2, g3 = fm.characteristic_values("High")  # triangle (0.50, 0.66, 0.84)
    assert g1 == pytest.approx((0.50 + 0.66 + 0.84) / 3)
    assert g2 == pytest.approx(0.66 + 0.02 / 6)
    assert g3 == pytest.approx(0.66)


def test_numeric_to_label_endpoints():
    assert fm.numeric_to_label(0.0) == "Unlikely"
    assert fm.numeric_to_label(0.5) == "Medium"
    assert fm.numeric_to_label(1.0) == "Extremely High"


# --- Quantifier weights (Sections 5.2 and 6.3) -------------------------------
def test_most_weights():
    assert fm.quantifier_weights(4, "Most") == pytest.approx([0, 0.4, 0.5, 0.1])


def test_at_least_half_weights():
    assert fm.quantifier_weights(4, "At least half") == pytest.approx([0.5, 0.5, 0, 0])


def test_mean_weights():
    assert fm.quantifier_weights(4, "Mean") == pytest.approx([0.25] * 4)


# --- LOWA / LWA worked examples ----------------------------------------------
def test_model1_annona_glabra_most():
    # Section 5.2: (M, VL, M, M) with "Most" -> Medium
    assert fm.lowa(["Medium", "Very Low", "Medium", "Medium"], "Most") == "Medium"


def test_model2_clidemia_hirta_at_least_half():
    # Section 6.3: values (H, VL, M, M), weights (VH, VH, M, H) -> High
    pairs = [("Very High", "High"), ("Very High", "Very Low"), ("Medium", "Medium"), ("High", "Medium")]
    result, transformed = fm.lwa_min(pairs, "At least half")
    assert transformed == ["High", "Very Low", "Medium", "Medium"]
    assert result == "High"


def test_model2_clidemia_mis():
    # Section 6.3: HA = H, NMD = M with weights (H, M) and "Mean" -> High
    result, transformed = fm.lwa_min([("High", "High"), ("Medium", "Medium")], "Mean")
    assert transformed == ["High", "Medium"]
    assert result == "High"


def test_usual_rounding_not_bankers():
    # k = 2 + round(0.5 * 1) = 3 with usual rounding (Python's round would give 2)
    assert fm.lowa(["Medium", "Low"], "Mean") == "Medium"
    assert fm.round_half_up(0.5) == 1
    assert fm.round_half_up(2.5) == 3
    assert fm.round_half_up(-0.5) == -1


def test_lowa_unanimous_and_bounded():
    for lab in fm.LABELS:
        for q in fm.QUANTIFIERS:
            assert fm.lowa([lab] * 4, q) == lab
    for combo in itertools.product(range(7), repeat=4):
        labels = [fm.LABELS[i] for i in combo]
        for q in fm.QUANTIFIERS:
            out = fm.LABEL_INDEX[fm.lowa(labels, q)]
            assert min(combo) <= out <= max(combo)


# --- Dispersal sub-model ----------------------------------------------------
@pytest.mark.parametrize("fn,xs", [
    (fm.ua_sf, [0, 1, 200, 501, 800, 1001, 5000]),
    (fm.ub_asr, [0, 5000, 10000, 50000, 100000, 1e6, 1e7, 2e7]),
    (fm.uc_via, [0, 3, 120, 601, 602, 1200, 2000]),
    (fm.ud_ldd, [0, 1, 2, 5, 10]),
])
def test_membership_in_unit_interval(fn, xs):
    for x in xs:
        assert 0.0 <= fn(x) <= 1.0


def test_category_ii_exponents():
    d = fm.compute_dispersal(sf=150, asr=15000, via_months=100, ldd=3)
    assert d["category"] == "II"
    assert d["adjusted"]["VIA"] == pytest.approx(fm.uc_via(100) ** 73.5)
    assert d["adjusted"]["SF"] == pytest.approx(fm.ua_sf(150) ** 6)
    assert d["adjusted"]["VIA"] == pytest.approx(0.557, abs=0.01)  # matches Fig. 6


def test_categories():
    assert fm.dispersal_category(150, 50000, 12) == "I"
    assert fm.dispersal_category(150, 15000, 100) == "II"
    assert fm.dispersal_category(300, 200000, 12) == "III"
    assert fm.dispersal_category(300, 50000, 12) == "IV"


def test_hamacher_identity_and_zero():
    for p in (0.0, 0.5, 1.0):
        assert fm.hamacher_tnorm(0.7, 1.0, p) == pytest.approx(0.7)
        assert fm.hamacher_tnorm(0.0, 0.0, p) == 0.0


# --- Model II quantifier cases ----------------------------------------------
def test_model2_all_cases_reachable():
    cases = set()
    for d, v, s in itertools.product(fm.LABELS, repeat=3):
        cases.add(fm.model2_quantifier(d, v, s)[1].split(":")[0])
    assert {"Case I", "Case II", "Case III", "Case I (otherwise)"} <= cases


def test_model2_case_examples():
    assert fm.model2_quantifier("High", "Low", "Medium")[0] == "At least half"
    assert fm.model2_quantifier("Low", "Very Low", "High")[0] == "Most"
    assert fm.model2_quantifier("High", "High", "High")[0] == "Mean"


# --- Full pipeline ----------------------------------------------------------
def test_assess_model2_uses_mis_weights():
    r = fm.assess(100, 10000, 12, 3, "Medium", "Medium", "Extremely High", "Extremely High", model="II")
    assert r["mis_transformed"] == ["High", "Medium"]
    assert r["main_factors"]["MIS"] == "High"


def test_assess_runs_for_both_models():
    for model in ("I", "II"):
        r = fm.assess(100, 10000, 12, 3, "Medium", "Medium", "Medium", "Medium", model=model)
        assert r["risk"] in fm.LABELS
        assert set(r["main_factors"]) == {"DIS", "VRS", "SGR", "MIS"}


# --- Model III: weighted MLIOWA (Section 7) ---------------------------------
def test_table8_inducing_values():
    sups, u = fm.mliowa_inducing_values(["Very High", "Very High", "Medium", "High"])
    assert sups == [3, 3, 2, 4]
    assert u == [4, 4, 2.5, 4]


def test_model3_most_weights():
    pairs = [("Very High", "High"), ("Very High", "Very Low"), ("Medium", "Medium"), ("High", "High")]
    _, d = fm.mliowa(pairs, "Most")
    assert d["weights"] == pytest.approx([1 / 3.65, 1 / 3.65, 0.65 / 3.65, 1 / 3.65])


def test_model3_clidemia_hirta_most():
    # Section 7: (H, VL, M, H) with "Most" -> round(3) = Medium
    pairs = [("Very High", "High"), ("Very High", "Very Low"), ("Medium", "Medium"), ("High", "High")]
    result, d = fm.mliowa(pairs, "Most")
    assert d["value"] == pytest.approx(3.0)
    assert result == "Medium"


def test_model3_at_least_half_equals_mean():
    # Section 7: the At least half weighting vector equals the Mean one
    pairs = [("Very High", "High"), ("Very High", "Very Low"), ("Medium", "Medium"), ("High", "High")]
    _, d = fm.mliowa(pairs, "At least half")
    assert d["weights"] == pytest.approx([0.25] * 4)


def test_assess_model3():
    r = fm.assess(100, 10000, 12, 3, "Medium", "Medium", "High", "Medium", model="III")
    assert r["risk"] in fm.LABELS
    assert r["quantifier"] == "At least half"
    r2 = fm.assess(100, 10000, 12, 3, "Medium", "Medium", "High", "Medium", model="III",
                   model3_quantifier="Most")
    assert r2["quantifier"] == "Most"
