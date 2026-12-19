"""Smoke tests: every page renders without an exception (Streamlit AppTest)."""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from streamlit.testing.v1 import AppTest  # noqa: E402

from invasive_risk.fuzzy_model import assess  # noqa: E402

INPUTS = {"sf": 100.0, "asr": 10000.0, "via": 12.0, "ldd": 3.0,
          "vrs": "Medium", "sgr": "Medium", "ha": "High", "nmd": "Medium"}


def _page(name):
    import importlib

    from app_pages.common import init_state

    init_state()
    importlib.import_module(f"app_pages.{name}").render()


def _run(at):
    at.run(timeout=60)
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_main_script_renders_home():
    at = _run(AppTest.from_file(os.path.join(ROOT, "invasive_risk_dashboard_app.py"), default_timeout=60))
    assert any("Invasive alien plant species risk" in m.value for m in at.markdown)


@pytest.mark.parametrize("name", ["home", "model_selection", "input_data", "results", "batch_assessment",
                                  "published_results", "contact", "model_analysis", "weed_risk_assessment",
                                  "method"])
def test_page_renders_empty_state(name):
    _run(AppTest.from_function(_page, args=(name,), default_timeout=60))


@pytest.mark.parametrize("model", ["I", "II", "III"])
def test_results_page_with_result(model):
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.session_state.user_inputs = dict(INPUTS)
    at.session_state.model = model
    at.session_state.results = assess(*INPUTS.values(), model=model)
    at.session_state.ranges = {"vrs": ("Low", "High")}
    at.session_state.species = "Test plant"
    _run(at)
    text = " ".join(m.value for m in at.markdown)
    assert "Uncertainty from your ranges" in text
    assert "Sensitivity analysis" in text


def test_results_page_from_shared_link():
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.query_params.update({"sf": "100", "asr": "10000", "via": "12", "ldd": "3", "vrs": "Low~High",
                            "sgr": "M", "ha": "H", "nmd": "M", "model": "II", "p": "0.5",
                            "species": "Linked plant"})
    _run(at)
    assert at.session_state.results["model"] == "II"
    assert at.session_state.ranges == {"vrs": ("Low", "High")}
    assert at.session_state.species == "Linked plant"


def test_results_page_bad_link_shows_error():
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.query_params.update({"sf": "abc", "asr": "1", "via": "1", "ldd": "1", "vrs": "M",
                            "sgr": "M", "ha": "M", "nmd": "M"})
    _run(at)
    assert at.error and "could not be opened" in at.error[0].value


def test_inputs_page_expert_mode():
    at = _run(AppTest.from_function(_page, args=("input_data",), default_timeout=60))
    at.radio[0].set_value("Several experts")
    _run(at)
    assert any("Combined ratings" in m.value for m in at.markdown)


def test_results_page_with_monotone_correction():
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    inp = {**INPUTS, "sf": 201.0, "asr": 10.0, "via": 120.0, "ldd": 0.0}
    at.session_state.user_inputs = inp
    at.session_state.monotone = True
    at.session_state.results = assess(*inp.values(), model="II", monotone=True)
    _run(at)
    text = " ".join(m.value for m in at.markdown)
    assert "Monotone correction" in text
    assert "What could lower the risk" in text
    assert at.session_state.results["monotone"]["dispersal_from"] is not None


def test_results_page_expert_disagreement():
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.session_state.user_inputs = dict(INPUTS)
    at.session_state.results = assess(*INPUTS.values(), model="II")
    at.session_state.experts = [{"Expert": "A", "VRS": "Low", "SGR": "Medium", "HA": "High", "NMD": "Medium"},
                                {"Expert": "B", "VRS": "High", "SGR": "Medium", "HA": "High", "NMD": "Medium"}]
    _run(at)
    assert any("type-2 levels" in (x.value or "") for x in list(at.warning) + list(at.success))
    text = " ".join(m.value for m in at.markdown)
    assert "Invasion history elsewhere" in text


def test_wra_page_scores_answers():
    at = AppTest.from_function(_page, args=("weed_risk_assessment",), default_timeout=60)
    at.session_state["wra_5.01"] = "Yes"      # aquatic: +5
    at.session_state["wra_4.04"] = "No"       # palatable: -1
    _run(at)
    text = " ".join(m.value for m in at.markdown)
    assert "Provisional score 4 (evaluate so far)" in text
    assert any(m.label == "Score" and m.value == "4" for m in at.metric)


def test_results_page_offers_climate_check():
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.session_state.user_inputs = dict(INPUTS)
    at.session_state.results = assess(*INPUTS.values(), model="II")
    at.session_state.species = "Lantana camara"
    _run(at)
    assert any("Climate match with Sri Lanka" in m.value for m in at.markdown)
    assert any(b.label.startswith("Check the climate match") for b in at.button)


def test_results_page_draws_climate_result():
    from invasive_risk import climate

    report = climate.envelope_match([(la / 2, lo / 2) for la in range(10, 40) for lo in range(190, 220)])
    report.update({"name": {"scientific": "Testus plantus L.", "canonical": "Testus plantus"}, "total": 999})
    at = AppTest.from_function(_page, args=("results",), default_timeout=60)
    at.session_state.user_inputs = dict(INPUTS)
    at.session_state.results = assess(*INPUTS.values(), model="II")
    at.session_state.species = "Testus plantus"
    at.session_state["climate::testus plantus"] = (report, None)
    _run(at)
    assert any("of Sri Lanka's land" in a.value for a in [*at.warning, *at.info])


def test_method_page_checks_its_equations_on_random_inputs():
    """The worked example recomputes each stage from the printed equations; it must
    agree with the model for any inputs, in every dispersal category."""
    import random

    from app_pages.method import _independent_checks
    from invasive_risk.fuzzy_model import LABELS, assess

    rng = random.Random(7)
    for _ in range(400):
        inputs = {"sf": rng.choice([0.5, 50, 150, 200, 201, 600, 1200]) * rng.uniform(0.5, 1.5),
                  "asr": 10 ** rng.uniform(1, 7.2), "via": rng.uniform(0, 1300), "ldd": rng.uniform(0, 10),
                  **{k: rng.choice(LABELS) for k in ("vrs", "sgr", "ha", "nmd")}}
        p = rng.choice([0.0, 0.5, 1.0])
        runs = {m: assess(*(inputs[k] for k in INPUTS), model=m, p=p) for m in ("I", "II", "III")}
        failed = [name for name, ok in _independent_checks(inputs, p, runs) if not ok]
        assert not failed, (inputs, p, failed)


def test_method_page_with_own_inputs():
    def page(inputs):
        import streamlit as st

        from app_pages.common import init_state
        init_state()
        st.session_state.user_inputs = dict(inputs)
        from app_pages import method
        method.render()

    at = _run(AppTest.from_function(page, args=(INPUTS,), default_timeout=60))
    assert any("Check passed" in s.value for s in at.success)
    assert len(at.latex) > 20
