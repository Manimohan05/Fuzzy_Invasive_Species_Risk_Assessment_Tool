"""Model analysis page: consistency check, global sensitivity, calibration."""

import hashlib
from pathlib import Path

import streamlit as st

from invasive_risk import fuzzy_model, research
from invasive_risk.analysis import rows_to_csv, template_csv
from app_pages.common import page_header, show_chart
from invasive_risk.charts import sobol_chart
from invasive_risk.fuzzy_model import MODEL_NAMES
from invasive_risk.research import calibrate, global_sensitivity, model_consistency


# Changes whenever the calculations do, so results saved on disk by an older version are not reused
CODE_VERSION = hashlib.md5(b"".join(Path(m.__file__).read_bytes() for m in (fuzzy_model, research))).hexdigest()


# Persisted to disk: the full scan takes about 15 s and its result only changes with the code
@st.cache_data(show_spinner=False, persist="disk")
def _consistency(p, monotone, code_version):
    return model_consistency(p, monotone)


@st.cache_data(show_spinner=False)
def _sobol(model, p, q3, monotone, n, around_items):
    around = dict(around_items) if around_items else None
    return global_sensitivity(model, p, q3, monotone, n=n, around=around)


def _consistency_tab():
    s = st.session_state
    st.markdown("""
    A sound risk model should be **monotone**: if a species spreads more, reproduces more easily or is
    moved more by people, its risk should never go down. This check raises each input one step at a
    time, across a grid of the other inputs, and counts how often the risk falls.
    """)
    monotone = st.toggle("Apply the monotone correction", value=False, key="an_mono",
                         help="Off: the paper's model as published. On: with the correction described below.")
    with st.spinner("Checking every combination…"):
        res = _consistency(float(s.hamacher_p), monotone, CODE_VERSION)

    st.markdown("### Dispersal sub-model")
    st.caption(f"Each trait raised one grid step while the other three take every grid value "
               f"(Hamacher p = {s.hamacher_p:g}). Grid points cluster at the category boundaries.")
    st.dataframe(res["dispersal"], hide_index=True, width="stretch")

    st.markdown("### Main aggregation")
    st.caption("Each of the five factors raised one level, for all 7⁵ = 16,807 combinations of levels.")
    for name, rows in res["models"].items():
        falls = sum(r["Risk falls"] for r in rows)
        st.markdown(f"**{name}**: " + ("monotone, no falls." if not falls else
                                       f"{falls:,} one-level increases lower the risk."))
        if falls:
            st.dataframe([r for r in rows if r["Risk falls"]], hide_index=True, width="stretch")

    with st.expander("Why this happens, and the correction", expanded=not monotone):
        st.markdown("""
        **Dispersal categories.** Section 4.2 sorts species into four categories by fixed thresholds
        (SF 200, ASR 20,000 and 100,000, VIA 120 months), and each category raises the membership
        functions to a different power (SF⁶ and VIA^73.5 in Category II, SF^0.5 in Category III).
        Crossing a threshold changes the power, so the dispersal score can drop sharply: a species
        with 201 seeds per fruit can score far lower than the same species with 200.

        **Model II quantifier.** Section 6.3 picks the quantifier (Mean, At least half or Most) from
        the dispersal and VRS levels. Raising either can switch to a quantifier that gives less weight
        to the highest factor, so the risk falls by up to two levels. This happens with the cases in
        the order printed in the paper too, not only with this tool's reading of them. Models I and
        III use one quantifier and are monotone.

        **Correction (optional, Input data → Advanced settings).** The result becomes the highest risk
        the model gives for any inputs at or below the user's, which is the smallest monotone function
        that never falls below the paper's model. Inside each dispersal category the score already
        rises with every trait, so only the top corner of each category below the inputs needs
        checking (at most 12 evaluations); for Model II, the lower DIS and VRS levels (at most 49).
        The correction only ever raises a result, which is the precautionary choice for invasive
        species, and it leaves results that were already consistent unchanged.
        """)


def _sobol_tab():
    s = st.session_state
    st.markdown("""
    Which inputs drive the risk level overall? **Sobol indices** split the variance of the risk level
    between the inputs. The *first-order* index is an input's effect on its own; the *total* index adds
    its interactions with the others. A total index near zero means the input barely matters.
    """)
    c1, c2, c3 = st.columns(3)
    with c1:
        model = st.selectbox("Model", ["I", "II", "III"], index=1, format_func=lambda m: MODEL_NAMES[m])
    with c2:
        scope = st.radio("Inputs vary over", ["Their whole range", "Near the current assessment"],
                         disabled=not s.results,
                         help="Near the current assessment: SF, ASR and VIA from half to double, LDD ±2, "
                              "and each rating one level either side.")
    with c3:
        n = st.select_slider("Samples", [512, 1024, 2048, 4096], value=2048,
                             help="More samples give narrower intervals; the model runs n × 10 times.")
    monotone = st.toggle("Apply the monotone correction", value=s.monotone, key="sobol_mono")
    around = None
    if scope.startswith("Near") and s.results:
        around = tuple(sorted(s.user_inputs.items()))
    with st.spinner(f"Running the model {n * 10:,} times…"):
        rows, info = _sobol(model, float(s.hamacher_p), s.model3_quantifier, monotone, n, around)
    if rows is None:
        st.info(info)
        return
    show_chart(sobol_chart(rows, s.dark_mode))
    st.dataframe([{k: v for k, v in r.items() if k != "key"} for r in rows], hide_index=True, width="stretch")
    st.caption(
        f"{info['runs']:,} model runs. Whole range: SF 1–2,000, ASR 10–10⁷ and VIA 1–1,000 months "
        "(log-uniform), LDD 0–10, ratings uniform over the seven levels, all independent. Estimators: "
        "Saltelli (2010) for first-order, Jansen (1999) for total; 95% bootstrap intervals. The risk "
        "is a level from 0 to 6, so the indices describe its spread across levels. First-order "
        "estimates are noisier than total ones; small negative values mean zero.")


def _calibration_tab():
    s = st.session_state
    st.markdown("""
    The importance weights (Table 5) come from three experts. Given species with a known risk level,
    this fits the weights to them and checks, on species held back from the fit, whether the fitted
    weights predict better than the experts' weights. Use the batch CSV format with an `nra` column.
    """)
    st.download_button("Download a template CSV", template_csv(), file_name="calibration_template.csv",
                       mime="text/csv")
    c1, c2 = st.columns(2)
    with c1:
        model = st.radio("Model", ["II", "III"], format_func=lambda m: MODEL_NAMES[m], horizontal=True)
    with c2:
        folds = st.slider("Cross-validation folds", 3, 10, 5)
    upload = st.file_uploader("Species with known risk levels (CSV)", type=["csv"], key="calib_upload")
    if upload is None:
        st.caption("The paper does not publish each species' inputs, so its 37 species cannot be used "
                   "here. Any list of assessed species with the eight inputs and a known level can.")
        return
    raw = upload.getvalue()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    with st.spinner("Fitting…"):
        report, problem = calibrate(text, model, float(s.hamacher_p), s.monotone, folds)
    if problem:
        st.error(problem)
        return
    st.markdown(f"**{report['n']} species**" + (f" ({report['skipped']} row(s) skipped)" if report["skipped"] else ""))
    st.dataframe(report["summary"], hide_index=True, width="stretch")
    st.markdown("**Weights**")
    st.dataframe(report["weights"], hide_index=True, width="stretch")
    st.caption(
        "Compare the first two rows: both are judged on species the weights were not fitted to. The "
        "third row is optimistic, because the weights were fitted to those species. Weighted kappa "
        "(quadratic) counts near-misses as partly right: 1 is perfect, 0 is chance. 'Folds agreeing' "
        "shows how stable each fitted weight is; with few species, expect the fit to vary. The fit "
        "changes one weight at a time from the experts' values (coordinate descent on the mean level "
        "difference), so it finds a good fit, not necessarily the best one.")
    st.download_button("Download the comparison (CSV)", rows_to_csv(report["summary"] + report["weights"]),
                       file_name="calibration.csv", mime="text/csv")


def render():
    page_header("Model analysis", eyebrow="Analysis", lede=
                "Research tools for the model itself: is it consistent, which inputs drive it, and do "
                "the experts' weights fit known assessments? These are extensions, not in the paper.")
    t1, t2, t3 = st.tabs(["Consistency check", "Global sensitivity", "Calibration"])
    with t1:
        _consistency_tab()
    with t2:
        _sobol_tab()
    with t3:
        _calibration_tab()
