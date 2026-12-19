"""Checks against everything the paper and its companion paper publish."""

import itertools

import pytest

from invasive_risk import fuzzy_model as fm
from invasive_risk.companion_dispersal import companion_dispersal
from invasive_risk.evaluation import (EXPERT_WEIGHTS, auc, fit_weights_auc, load_new_plants, new_plant_test,
                                      paper_fit)
from invasive_risk.paper_data import EXISTING_DETAILS_DATA, PUBLISHED_RESULTS


@pytest.fixture(scope="module")
def fit():
    return paper_fit()


def test_published_tables_agree_with_each_other():
    assert len(PUBLISHED_RESULTS) == 37
    short = {"L": "Low", "M": "Medium", "H": "High", "VH": "Very High"}
    for (_, codes, _, _), row in zip(PUBLISHED_RESULTS, EXISTING_DETAILS_DATA):
        c = codes.split()
        assert len(c) == 9
        assert (short[c[5]], short[c[8]]) == (row["Model II"], row["NRA"])


def test_model1_tables_fit_every_species(fit):
    # Only with "Mean" as the plain rounded average; the recursion fits 24 of 37
    assert all(r["Model I"] for r in fit)


def test_number_of_published_results_reproduced(fit):
    assert sum(r["Model II"] for r in fit) == 37
    assert sum(r["Model III"] for r in fit) == 36
    assert sum(r["Models I and II"] for r in fit) == 32
    assert sum(r["All models"] for r in fit) == 21
    assert sum(r["Results reproduced (of 6)"] for r in fit) == 205


def test_mean_is_the_rounded_average():
    # 2.5 -> 3 and 3.5 -> 4, rounded once
    assert fm.lowa(["High", "Medium", "Low", "Very Low"], "Mean") == "Medium"
    assert fm.lowa(["High", "High", "Medium", "Medium"], "Mean") == "High"


def test_model1_equals_model3_at_least_half():
    for combo in itertools.product(fm.LABELS[::2], repeat=5):
        assert (fm.aggregate(*combo, model="I")["risk"]
                == fm.aggregate(*combo, model="III", model3_quantifier="At least half")["risk"])


# --- Companion paper ---------------------------------------------------------
def test_companion_bounds_and_extremes():
    low, high = companion_dispersal(0, 0, 0, 0), companion_dispersal(5000, 1e8, 5000, 10)
    assert all(v < 5 for v in low["scores"].values())
    assert all(v == pytest.approx(100, abs=0.1) for v in high["scores"].values())
    assert high["levels"]["Chang"] == "Extremely High"


def test_companion_rises_with_each_trait_inside_a_category():
    base = [50, 5000, 12, 3]
    for i, higher in enumerate((150, 15000, 30, 7)):
        up = list(base)
        up[i] = higher
        for method in ("Chang", "Buckley"):
            assert companion_dispersal(*up)["scores"][method] > companion_dispersal(*base)["scores"][method]


def test_companion_categories():
    assert companion_dispersal(10, 20000, 36, 0)["category"] == "I"
    assert companion_dispersal(10, 20001, 36, 0)["category"] == "II"
    assert companion_dispersal(10, 20000, 37, 0)["category"] == "II"


# One set of traits per species that gives both scores in the companion paper
# (within one point), the dispersal level in the main paper and its seed rain.
CROSS = [
    ("Clidemia hirta", 201, 324, 4),
    ("Miconia calvescens", 201, 924, 4.75),
    ("Annona glabra", 201, 32, 2.75),
    ("Clusia rosea", 37, 34, 5),
    ("Dillenia suffructicosa", 201, 30, 2),
    ("Ageratina riparia", 22, 1, 5),
    ("Mimosa invisa", 80, 588, 5.25),
    ("Myroxylon balsamum", 1, 34, 4.75),
    ("Tithonia diversiflora", 58, 2, 4),
    ("Mikania micrantha", 275, 2, 6),
    ("Prosopis juliflora", 201, 324, 4.5),
    ("Ulex europaeus", 15, 204, 5.25),
    ("Mimosa pigra", 60, 300, 5.5),
    ("Chromolaena odorata", 37, 372, 4.5),
    ("Parthenium hysterophorus", 28, 0, 5.25),
    ("Imperata cylindrica", 325, 324, 4.25),
    ("Sphagneticola trilobata", 80, 33, 3.75),
]


@pytest.mark.parametrize("species,sf,via,ldd", CROSS)
def test_both_papers_fit_one_set_of_traits(species, sf, via, ldd):
    codes, asr, scores = {r[0]: r[1:] for r in PUBLISHED_RESULTS}[species]
    out = companion_dispersal(sf, asr, via, ldd)["scores"]
    assert (out["Chang"], out["Buckley"]) == (pytest.approx(scores[0], abs=1), pytest.approx(scores[1], abs=1))
    short = dict(zip(("U", "VL", "L", "M", "H", "VH", "EH"), fm.LABELS))
    assert fm.compute_dispersal(sf, asr, via, ldd)["label"] == short[codes.split()[0]]


# --- Plants that are not in the paper ----------------------------------------
def test_auc():
    assert auc([3, 2, 1, 0], [True, True, False, False]) == 1
    assert auc([1, 1], [True, False]) == 0.5


def test_new_plants_are_new_and_beat_chance():
    plants = load_new_plants()
    assert not {p["species"].lower() for p in plants} & {r[0].lower() for r in PUBLISHED_RESULTS}
    result = new_plant_test()
    assert result["n"] == len(plants)
    for row in result["summary"]:
        assert 0.55 < row["AUC"] < 0.9


def test_graded_result_separates_better_than_levels():
    aucs = {r["Method"]: r["AUC"] for r in new_plant_test()["summary"]}
    for m in ("I", "II", "III"):
        assert aucs[f"Model {m}, graded (2-tuple value)"] > aucs[f"Model {m}"]
    assert aucs["Model II, monotone correction"] > aucs["Model II"]


def test_weight_fit_never_does_worse_than_experts_on_its_own_data():
    plants = load_new_plants()[:40]
    from invasive_risk.fuzzy_model import compute_dispersal
    for p in plants:
        p["dis"] = compute_dispersal(p["sf"], p["asr"], p["via"], p["ldd"])["label"]
    w, fitted = fit_weights_auc(plants, "III", sweeps=1)
    from invasive_risk.evaluation import _graded_scores
    assert fitted >= auc(_graded_scores(plants, EXPERT_WEIGHTS, "III"), [p["weed"] for p in plants])
    assert set(w) == set(EXPERT_WEIGHTS)
