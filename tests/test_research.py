"""Research extensions: consistency check, monotone correction, management
options, Sobol indices, weighted kappa, calibration, expert envelope."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invasive_risk.analysis import weighted_kappa  # noqa: E402
from invasive_risk.fuzzy_model import LABEL_INDEX, LABELS, aggregate, assess, compute_dispersal  # noqa: E402
from invasive_risk.research import (  # noqa: E402
    aggregation_consistency,
    calibrate,
    dispersal_consistency,
    expert_envelope,
    global_sensitivity,
    management_options,
)

INPUTS = {"sf": 100.0, "asr": 10000.0, "via": 12.0, "ldd": 3.0,
          "vrs": "Medium", "sgr": "Medium", "ha": "High", "nmd": "High"}


# --- Findings about the paper's model --------------------------------------
def test_paper_dispersal_falls_across_sf_200():
    # Category II (SF^6, VIA^73.5) at SF 200, Category IV at SF 201
    assert compute_dispersal(200, 10, 120, 0)["label"] == "High"
    assert compute_dispersal(201, 10, 120, 0)["label"] == "Unlikely"


def test_paper_dispersal_falls_across_via_120():
    assert compute_dispersal(1, 10, 120, 0)["label"] == "Medium"
    assert compute_dispersal(1, 10, 121, 0)["label"] == "Unlikely"


def test_paper_model2_falls_when_dis_rises():
    base = ("Very High", "Unlikely", "Unlikely", "Unlikely")
    assert aggregate("Unlikely", *base, model="II")["risk"] == "Medium"
    assert aggregate("Very Low", *base, model="II")["risk"] == "Very Low"


def test_consistency_counts_paper_model():
    disp = {r["Trait"][:4]: r for r in dispersal_consistency()}
    assert all(disp[k]["Score falls"] > 0 for k in ("Seed", "Annu"))
    assert disp["Long"]["Score falls"] == 0
    rows = aggregation_consistency("II")
    assert rows[0]["Risk falls"] > 0 and rows[1]["Risk falls"] > 0  # DIS, VRS
    assert all(r["Risk falls"] == 0 for r in rows[2:])
    for model, q3 in (("I", "At least half"), ("III", "At least half"), ("III", "Most")):
        assert all(r["Risk falls"] == 0 for r in aggregation_consistency(model, q3))


# --- The monotone correction -------------------------------------------------
def test_correction_removes_every_fall():
    assert all(r["Score falls"] == 0 for r in dispersal_consistency(monotone=True))
    assert all(r["Risk falls"] == 0 for r in aggregation_consistency("II", monotone=True))


def test_correction_fixes_the_examples():
    assert compute_dispersal(201, 10, 120, 0, monotone=True)["label"] == "High"
    r = assess(201, 10, 120, 0, "Medium", "Medium", "Medium", "Medium", "II", monotone=True)
    assert r["monotone"]["dispersal_from"] == (200.0, 10, 120)
    assert LABEL_INDEX[r["risk"]] >= LABEL_INDEX[r["monotone"]["risk_paper"]]


def _random_inputs(rng):
    return {"sf": 10 ** rng.uniform(0, 3.3), "asr": 10 ** rng.uniform(1, 7), "via": 10 ** rng.uniform(0, 3),
            "ldd": rng.uniform(0, 10), **{k: rng.choice(LABELS) for k in ("vrs", "sgr", "ha", "nmd")}}


def _risk(inp, model, monotone):
    return LABEL_INDEX[assess(*(inp[k] for k in ("sf", "asr", "via", "ldd", "vrs", "sgr", "ha", "nmd")),
                              model=model, monotone=monotone)["risk"]]


def test_correction_never_lowers_and_is_monotone_on_random_pairs():
    rng = random.Random(7)
    for _ in range(300):
        x = _random_inputs(rng)
        for model in ("I", "II", "III"):
            assert _risk(x, model, True) >= _risk(x, model, False)
        # y >= x in every input
        y = {k: (v * rng.uniform(1, 3) if k in ("sf", "asr", "via") else
                 min(10, v + rng.uniform(0, 3)) if k == "ldd" else
                 LABELS[min(6, LABEL_INDEX[v] + rng.randint(0, 2))]) for k, v in x.items()}
        assert _risk(y, "II", True) >= _risk(x, "II", True)


def test_correction_leaves_consistent_results_alone():
    r0 = assess(*INPUTS.values(), model="II")
    r1 = assess(*INPUTS.values(), model="II", monotone=True)
    assert r0["risk"] == r1["risk"] and r1["monotone"]["levels_from"] is None


# --- Management options --------------------------------------------------------
def test_management_options_lower_the_risk():
    opt = management_options(INPUTS, "II")
    assert opt["options"]
    for row in opt["options"]:
        assert LABEL_INDEX[row["Risk level"]] < LABEL_INDEX[opt["current"]]
        assert row["Smallest change"][0].isupper()


def test_management_options_none_when_already_lowest():
    inp = {**INPUTS, "ha": "Unlikely", "nmd": "Unlikely"}
    assert management_options(inp, "II")["options"] == []


# --- Sobol indices -------------------------------------------------------------
def test_global_sensitivity_shape_and_reproducible():
    rows, info = global_sensitivity("II", n=256, n_boot=50)
    rows2, _ = global_sensitivity("II", n=256, n_boot=50)
    assert len(rows) == 8 and info["runs"] == 256 * 10
    assert [r["Total effect ST"] for r in rows] == [r["Total effect ST"] for r in rows2]
    assert all(r["Total effect ST"] > -0.05 for r in rows)


def test_global_sensitivity_near_inputs():
    rows, _ = global_sensitivity("I", n=128, around=INPUTS, n_boot=20)
    assert rows is None or len(rows) == 8


# --- Weighted kappa ------------------------------------------------------------
def test_weighted_kappa():
    assert weighted_kappa([("Low", "Low"), ("High", "High"), ("Medium", "Medium")]) == 1.0
    assert abs(weighted_kappa([("High", "High"), ("Low", "Medium"), ("Medium", "Medium")]) - 2 / 3) < 1e-9
    assert weighted_kappa([("Low", "Low")]) is None


# --- Calibration -----------------------------------------------------------------
def _synthetic_csv(true_w, true_m, n=40, seed=3):
    rng = random.Random(seed)
    lines = ["species,sf,asr,via,ldd,vrs,sgr,ha,nmd,nra"]
    for i in range(n):
        sf, asr = rng.choice([5, 50, 150, 300, 800]), rng.choice([100, 5000, 50000, 500000])
        via, ldd = rng.choice([6, 24, 200]), rng.randint(0, 10)
        v, s, h, m = (rng.choice(LABELS) for _ in range(4))
        dis = compute_dispersal(sf, asr, via, ldd)["label"]
        nra = aggregate(dis, v, s, h, m, "II", weights=true_w, mis_weights=true_m)["risk"]
        lines.append(f"sp{i},{sf},{asr},{via},{ldd},{v},{s},{h},{m},{nra}")
    return "\n".join(lines)


def test_calibration_recovers_known_weights():
    true_w = {"DIS": "High", "VRS": "Medium", "SGR": "Very High", "MIS": "Low"}
    report, problem = calibrate(_synthetic_csv(true_w, {"HA": "Medium", "NMD": "High"}))
    assert problem is None and report["n"] == 40
    fitted = {r["Weight"]: r["Fitted on all data"] for r in report["weights"]}
    assert all(fitted[k] == v for k, v in true_w.items())
    assert report["summary"][1]["Exact match"].startswith("40 of 40")


def test_calibration_needs_data():
    assert calibrate("species,sf,asr,via,ldd,vrs,sgr,ha,nmd\nx,1,1,1,1,M,M,M,M")[1]
    small = _synthetic_csv({"DIS": "High", "VRS": "High", "SGR": "High", "MIS": "High"},
                           {"HA": "High", "NMD": "High"}, n=5)
    assert "at least 8" in calibrate(small)[1]
    assert calibrate(small, model="I")[1]


# --- Several experts ----------------------------------------------------------------
def test_expert_envelope():
    experts = [{"VRS": "Low", "SGR": "Medium", "HA": "High", "NMD": "Medium"},
               {"VRS": "High", "SGR": "Medium", "HA": "High", "NMD": "Low"}]
    assert expert_envelope(experts) == {"vrs": ("Low", "High"), "nmd": ("Low", "Medium")}


# --- Several experts: interval type-2 ----------------------------------------------
def _experts(*vrs):
    return [{"VRS": v, "SGR": "Medium", "HA": "High", "NMD": "Medium"} for v in vrs]


def test_type2_single_rating_is_its_label():
    from invasive_risk.research import expert_type2
    t2 = expert_type2(_experts("Medium", "Medium"))
    assert t2["vrs"]["labels"] == ("Medium", "Medium")
    assert abs(t2["vrs"]["interval"][0] - 0.5) < 1e-6 and abs(t2["vrs"]["interval"][1] - 0.5) < 1e-6


def test_type2_narrows_as_experts_agree():
    from invasive_risk.research import expert_type2
    width = lambda t: t["vrs"]["interval"][1] - t["vrs"]["interval"][0]  # noqa: E731
    two = expert_type2(_experts("Medium", "High"))
    five = expert_type2(_experts("Medium", "Medium", "Medium", "Medium", "High"))
    assert width(five) < width(two)
    # a lone dissenter widens it less than the lowest-to-highest envelope
    lone = expert_type2(_experts("Medium", "Medium", "Medium", "Medium", "Very High"))
    assert lone["vrs"]["labels"] == ("Medium", "High")
    assert expert_envelope(_experts("Medium", "Medium", "Medium", "Medium", "Very High"))["vrs"] == ("Medium", "Very High")


def test_km_centroid_of_type1_set_is_its_centroid():
    from invasive_risk.research import _GRID, km_centroid, label_membership
    mf = [label_membership("High", x) for x in _GRID]
    cl, cr = km_centroid(mf, mf)
    expected = sum(x * m for x, m in zip(_GRID, mf)) / sum(mf)
    assert abs(cl - expected) < 1e-6 and abs(cr - expected) < 1e-6


# --- Invasion history (GRIIS via GBIF), with a fake API ---------------------------------
def _fake_gbif(url):
    if "species/match" in url:
        if "Fakeus" in url:
            return {"matchType": "HIGHERRANK", "canonicalName": "Plantae", "rank": "KINGDOM"}
        return {"matchType": "EXACT", "canonicalName": "Lantana camara", "scientificName": "Lantana camara L.",
                "family": "Verbenaceae", "usageKey": 1, "rank": "SPECIES"}
    if "dataset/search" in url:
        return {"count": 3, "endOfRecords": True, "results": [
            {"key": "d1", "title": "Global Register of Introduced and Invasive Species - Kenya"},
            {"key": "d2", "title": "Global Register of Introduced and Invasive Species- Fiji"},
            {"key": "x", "title": "Some other checklist"}]}
    if "species/search" in url:
        return {"count": 3, "endOfRecords": True, "results": [
            {"key": 11, "datasetKey": "d1", "canonicalName": "Lantana camara"},
            {"key": 12, "datasetKey": "d2", "canonicalName": "Lantana camara"},
            {"key": 13, "datasetKey": "x", "canonicalName": "Lantana camara"}]}
    if url.endswith("/11/verbatim"):
        return {"extensions": {
            "http://rs.gbif.org/terms/1.0/SpeciesProfile": [{"http://rs.gbif.org/terms/1.0/isInvasive": "Invasive"}],
            "http://rs.gbif.org/terms/1.0/Distribution": [{"http://rs.tdwg.org/dwc/terms/establishmentMeans": "introduced"}]}}
    if url.endswith("/12/verbatim"):
        raise OSError("connection reset")
    raise AssertionError(url)


def test_invasion_history_with_fake_gbif():
    from invasive_risk.griis import invasion_history
    report, problem = invasion_history("Lantana camara", fetch=_fake_gbif, workers=1)
    assert problem is None
    assert report["countries"] == 2 and report["invasive"] == 1
    assert report["rows"][0] == {"Country or region": "Kenya", "Locality": "", "Establishment": "Introduced",
                                 "Invasive": "Yes"}
    assert report["rows"][1]["Invasive"] == "Status unavailable"


def test_invasion_history_unknown_name_and_offline():
    from invasive_risk.griis import invasion_history
    assert "does not recognise" in invasion_history("Notaplantus Fakeus", fetch=_fake_gbif)[1]

    def offline(url):
        raise OSError("no network")
    assert "could not be reached" in invasion_history("Lantana camara", fetch=offline)[1]
