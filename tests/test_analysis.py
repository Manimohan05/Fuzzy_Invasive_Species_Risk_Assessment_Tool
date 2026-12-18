"""Tests for comparison, sensitivity, batch and report helpers."""

import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from invasive_risk import analysis as an  # noqa: E402
from invasive_risk.fuzzy_model import LABELS  # noqa: E402

INPUTS = {"sf": 100.0, "asr": 10000.0, "via": 12.0, "ldd": 3.0,
          "vrs": "Medium", "sgr": "Medium", "ha": "High", "nmd": "Medium"}


def test_compare_models_has_all_models():
    rows = an.compare_models(INPUTS)
    assert len(rows) == 4
    assert all(r["Risk level"] in LABELS for r in rows)


def test_linguistic_sensitivity_marks_current():
    rows = an.linguistic_sensitivity(INPUTS, "II")
    assert len(rows) == 4
    assert rows[0]["Medium"].endswith("◀")
    assert sum(v.endswith("◀") for r in rows for v in r.values()) == 4


def test_numeric_sensitivity_respects_limits():
    rows = an.numeric_sensitivity({**INPUTS, "ldd": 9.5}, "II")
    ldd_values = [r["Value"] for r in rows if r["Input"].startswith("Long")]
    assert max(ldd_values) <= 10 and min(ldd_values) >= 0


def test_hamacher_sensitivity_range():
    rows = an.hamacher_sensitivity(INPUTS, "II")
    assert [r["p"] for r in rows] == [i / 10 for i in range(11)]


def test_stability_counts():
    s = an.stability(INPUTS, "II")
    assert s["base"] in LABELS
    assert s["unchanged"] + len(s["flips"]) == s["tested"] > 0


def test_batch_template_round_trip():
    rows, problem = an.batch_assess(an.template_csv())
    assert problem is None
    assert len(rows) == 2
    assert all(r["error"] == "" for r in rows)
    assert all(r[m] in LABELS for r in rows for m in ("model_I", "model_II", "model_III"))
    out = list(csv.DictReader(io.StringIO(an.rows_to_csv(rows))))
    assert out[0]["species"] == "Example species A"


def test_batch_reports_row_errors():
    text = "species,sf,asr,via,ldd,vrs,sgr,ha,nmd\nBad,abc,10000,12,11,Huge,M,H,M\n"
    rows, problem = an.batch_assess(text)
    assert problem is None
    err = rows[0]["error"]
    assert "sf" in err and "ldd" in err and "vrs" in err


def test_batch_missing_columns_and_empty():
    assert an.batch_assess("species,sf\nA,1\n")[1].startswith("Missing column")
    assert an.batch_assess("")[1] == "The file is empty."
    assert "no data rows" in an.batch_assess("species,sf,asr,via,ldd,vrs,sgr,ha,nmd\n")[1]


def test_batch_accepts_bom_case_and_abbreviations():
    text = "\ufeffSpecies,SF,ASR,VIA,LDD,VRS,SGR,HA,NMD\nA,10,500,6,1,vl,EH,medium,U\n"
    rows, problem = an.batch_assess(text)
    assert problem is None and rows[0]["error"] == ""


def test_markdown_report_contains_result():
    from invasive_risk.fuzzy_model import assess
    r = assess(*(INPUTS[k] for k in an.INPUT_KEYS), model="II")
    md = an.markdown_report(INPUTS, r, "Test plant")
    assert "Test plant" in md and r["risk"] in md and "Dispersal sub-model" in md


def test_batch_error_rows_keep_numeric_column_empty():
    # None (not "") keeps the column numeric for Streamlit's table display
    text = "species,sf,asr,via,ldd,vrs,sgr,ha,nmd\nBad,abc,1,1,1,M,M,M,M\nGood,1,1,1,1,M,M,M,M\n"
    rows, _ = an.batch_assess(text)
    assert rows[0]["dispersal_score"] is None
    assert isinstance(rows[1]["dispersal_score"], float)
    assert an.rows_to_csv(rows).splitlines()[1].startswith("2,Bad,,")
