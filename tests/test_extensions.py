"""Tests for the extensions: 2-tuples, experts, ranges, validation, reports, charts."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invasive_risk import analysis as an  # noqa: E402
from invasive_risk import fuzzy_model as fm  # noqa: E402
from invasive_risk.paper_data import EXISTING_DETAILS_DATA  # noqa: E402

INPUTS = {"sf": 100.0, "asr": 10000.0, "via": 12.0, "ldd": 3.0,
          "vrs": "Medium", "sgr": "Medium", "ha": "High", "nmd": "Medium"}


# --- 2-tuple ----------------------------------------------------------------
def test_delta_translation():
    assert fm.delta(3.0) == ("Medium", 0.0)
    label, alpha = fm.delta(3.3)
    assert label == "Medium" and alpha == pytest.approx(0.3)
    label, alpha = fm.delta(3.5)  # halves round up
    assert label == "High" and alpha == pytest.approx(-0.5)
    assert fm.delta(-1)[0] == "Unlikely" and fm.delta(9)[0] == "Extremely High"


def test_format_two_tuple():
    assert fm.format_two_tuple("High", 0.0) == "High"
    assert fm.format_two_tuple("High", -0.25) == "High (-0.25)"


def test_two_tuple_model1_is_plain_mean():
    r = fm.assess(*(INPUTS[k] for k in an.INPUT_KEYS), model="I")
    idx = [fm.LABEL_INDEX[v] for v in r["main_factors"].values()][:3]
    mis = (fm.LABEL_INDEX["High"] + fm.LABEL_INDEX["Medium"]) / 2
    assert r["two_tuple"]["beta"] == pytest.approx((sum(idx) + mis) / 4)


def test_two_tuple_model3_matches_paper_example_value():
    # Same inputs as Section 7's Clidemia hirta example give beta = 3 (Medium, 0)
    pairs = [("Very High", "High"), ("Very High", "Very Low"), ("Medium", "Medium"), ("High", "High")]
    _, d = fm.mliowa(pairs, "Most")
    assert fm.delta(d["value"]) == ("Medium", pytest.approx(0.0))


def test_two_tuple_present_for_all_models():
    for m in ("I", "II", "III"):
        tt = fm.assess(*(INPUTS[k] for k in an.INPUT_KEYS), model=m)["two_tuple"]
        assert tt["label"] in fm.LABELS and -0.5 <= tt["alpha"] < 0.5


# --- Several experts ----------------------------------------------------------
def test_combine_experts():
    assert fm.combine_experts(["High", "High", "High"]) == "High"
    assert fm.combine_experts(["Medium", "High"]) == "High"  # 3 + round(0.5) = 4
    assert fm.combine_experts(["Low", "Medium", "Very High"], "Mean") in fm.LABELS
    with pytest.raises(ValueError):
        fm.combine_experts([])


# --- Ranges -----------------------------------------------------------------
def test_central_label():
    assert an.central_label("Medium", "Medium") == "Medium"
    assert an.central_label("Low", "High") == "Medium"
    assert an.central_label("Medium", "High") == "High"  # precautionary rounding


def test_range_outcomes_counts():
    out = an.range_outcomes(INPUTS, {"vrs": ("Low", "High"), "ha": ("Medium", "High")}, "II")
    assert out["combinations"] == 3 * 2
    assert sum(out["counts"].values()) == 6
    assert out["varied"] == ["vrs", "ha"]
    assert fm.LABEL_INDEX[out["lowest"]] <= fm.LABEL_INDEX[out["highest"]]


def test_range_outcomes_single_point():
    out = an.range_outcomes(INPUTS, {}, "II")
    assert out["combinations"] == 1 and out["lowest"] == out["highest"]


# --- Agreement and validation -----------------------------------------------
def test_paper_agreement_numbers():
    rows = {r["Dataset"]: r for r in an.paper_agreement(EXISTING_DETAILS_DATA)}
    assert rows["Table 6 - Test"]["Species"] == 27
    assert rows["Table 6 - Test"]["Model II = NRA"] == 25
    assert rows["Table 7 - Validation"]["Species"] == 10
    assert rows["Table 7 - Validation"]["Model II = NRA"] == 8
    assert all(r["Within one level"] == r["Species"] for r in rows.values())


def test_agreement_stats():
    a = an.agreement([("High", "High"), ("Medium", "High"), ("Very High", "Low")])
    assert a["n"] == 3 and a["exact"] == 1 and a["within_one"] == 2
    assert a["bias"] == pytest.approx((0 - 1 + 3) / 3)


def test_validation_report():
    rows = []
    for name in ("A", "B", "C"):
        r = fm.assess(*(INPUTS[k] for k in an.INPUT_KEYS), model="II")
        rows.append(f"{name},100,10000,12,3,M,M,H,M,{r['risk']}")
    text = "species,sf,asr,via,ldd,vrs,sgr,ha,nmd,nra\n" + "\n".join(rows) + "\nD,1,1,1,1,M,M,M,M,\n"
    report, problem = an.validation_report(text)
    assert problem is None
    assert report["n"] == 3 and report["skipped"] == 1
    m2 = [s for s in report["summary"] if s["Model"].startswith("Model II")][0]
    assert m2["Exact match"].startswith("3 ")
    assert len(report["p_sweep"]) == 11


def test_validation_needs_nra_column():
    report, problem = an.validation_report(an.template_csv())
    assert report is None and "nra" in problem


def test_batch_keeps_nra_and_two_tuple_columns():
    text = "species,sf,asr,via,ldd,vrs,sgr,ha,nmd,nra\nA,100,10000,12,3,M,M,H,M,High\n"
    rows, problem = an.batch_assess(text)
    assert problem is None
    assert rows[0]["nra"] == "High" and rows[0]["model_II_2tuple"]


def test_batch_bad_nra_is_reported():
    text = "species,sf,asr,via,ldd,vrs,sgr,ha,nmd,nra\nA,100,10000,12,3,M,M,H,M,Huge\n"
    rows, _ = an.batch_assess(text)
    assert "nra" in rows[0]["error"]


# --- Reports and charts -----------------------------------------------------
def test_pdf_report():
    from invasive_risk.pdf_report import pdf_report
    r = fm.assess(*(INPUTS[k] for k in an.INPUT_KEYS), model="III")
    pdf = pdf_report(INPUTS, r, "Lantana camara — test ≤ →", [("Extra", ["line one"])])
    assert pdf[:5] == b"%PDF-" and len(pdf) > 2000


@pytest.mark.parametrize("factor", ["SF", "ASR", "VIA", "LDD"])
@pytest.mark.parametrize("dark", [False, True])
def test_membership_chart_builds(factor, dark):
    from invasive_risk.charts import membership_chart
    spec = membership_chart(factor, {"SF": 150, "ASR": 15000, "VIA": 100, "LDD": 3}[factor], "II", dark).to_dict()
    assert spec["layer"]


def test_guidance_covers_every_level():
    from invasive_risk.rating_guide import LEVEL_GUIDE
    for key in an.LINGUISTIC_KEYS:
        assert list(LEVEL_GUIDE[key]["levels"]) == fm.LABELS
