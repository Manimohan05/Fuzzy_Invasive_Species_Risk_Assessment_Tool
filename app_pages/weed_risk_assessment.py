"""Weed risk assessment page: the Australian WRA (HPWRA version) as a benchmark."""

import csv
import io

import streamlit as st

from invasive_risk import weed_risk_assessment as wra
from app_pages.common import page_header
from app_pages.climate_section import climate_section

YES_NO = ["Not answered", "Yes", "No"]
YES_NO_UNKNOWN = ["Not answered", "Yes", "No", "Unknown"]
CLIMATE = ["Not answered", "Low", "Intermediate", "High"]
GENERATION = ["Not answered", "1 year", "2 or 3 years", "4 years or more"]
_CODE = {"Yes": "y", "No": "n", "Unknown": "?", "1 year": "1", "2 or 3 years": "2-3", "4 years or more": "4+",
         "Low": 0, "Intermediate": 1, "High": 2}
OUTCOME_STYLE = {"Low risk": "success-card", "Evaluate": "warning-card", "High risk": "danger-card"}


def _options(code):
    if code in ("2.01", "2.02"):
        return CLIMATE
    if code == "6.07":
        return GENERATION
    if code == "2.05":
        return YES_NO_UNKNOWN
    return YES_NO


def _points_hint(code, yes, no):
    if code in ("2.01", "2.02"):
        return "sets the multiplier for section 3"
    if code == "2.05":
        return "scored through 3.01: if not naturalized, yes −2, unknown −1"
    if code == "6.07":
        return "1 year +1, 2–3 years 0, 4+ years −1"
    if code == "3.01":
        return "yes +1 × multiplier; no: see 2.05"
    if code.startswith("3."):
        return f"yes +{yes} × multiplier"
    if code in ("1.02", "1.03"):
        return f"yes {yes:+d}, no {no:+d}; only if 1.01 is yes"
    return f"yes {yes:+d}, no {no:+d}"


def _answers():
    out = {}
    for code, *_ in wra.QUESTIONS:
        v = st.session_state.get(f"wra_{code}", "Not answered")
        if v != "Not answered":
            out[code] = _CODE[v]
    return out


def _csv(species, answers, result):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Species", species])
    w.writerow(["Question", "Text", "Answer", "Points"])
    for code, text, *_ in wra.QUESTIONS:
        p = result["points"][code]
        w.writerow([code, text, answers.get(code, ""), "" if p is None else p])
    w.writerow(["Total", "", "", result["total"]])
    w.writerow(["Outcome", result["outcome"], "", ""])
    return buf.getvalue().encode("utf-8")


def _summary(species, answers, result):
    s = st.session_state
    if not answers:
        st.info("Answer the questions below; the score and outcome appear here as you go.")
        return
    if result["valid"]:
        st.markdown(f'<div class="{OUTCOME_STYLE[result["outcome"]]}"><div class="card-title">WRA score '
                    f'{result["total"]}: {result["outcome"]}</div>{result["advice"]}</div>',
                    unsafe_allow_html=True)
    else:
        # Too few answers: show the running score without an outcome colour
        st.markdown(f'<div class="info-card"><div class="card-title">Provisional score {result["total"]} '
                    f'({result["outcome"].lower()} so far)</div>Not yet a valid assessment: answer at least '
                    f'2 biogeography, 2 undesirable attribute and 6 biology and ecology questions.</div>',
                    unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Score", result["total"])
    c2.metric("Answered", sum(1 for v in answers.values() if v != "?"), help="Of 49 questions")
    c3.metric("Section 3 multiplier", f"×{result['multiplier']:g}")
    c4.metric("Fuzzy model", s.results["risk"] if s.results else "Not run")
    counts = " · ".join(f"{g}: {n} (min {wra.MIN_ANSWERS[g]})" for g, n in result["counts"].items())
    st.caption(f"Answered by group: {counts}. Bands: below 1 low risk, 1 to 6 evaluate, 7 or more high risk.")
    st.download_button("Answers and score (CSV)", _csv(species, answers, result),
                       file_name=f"{(species or 'species').replace(' ', '_')}_wra.csv", mime="text/csv")


def render():
    s = st.session_state
    page_header("Weed risk assessment", eyebrow="Benchmark",
                lede="The Australian Weed Risk Assessment (Pheloung, Williams and Halloy 1999), in the "
                     "form used by the Hawaii-Pacific WRA: 49 questions with fixed points. It is the most "
                     "widely used screening system, so it is offered here as an independent check on the "
                     "fuzzy model's result. An extension, not part of the paper.")
    species = st.text_input("Species name (optional)", value=s.species, key="wra_species")
    if species.strip() != s.species:
        s.species = species.strip()

    summary = st.container()

    with st.expander("Climate questions 2.01 and 2.02 from the climate check", expanded=False):
        report = climate_section(s.species, heading=False, button_key="wra_climate_btn")
        if report:
            sug = wra.suggest_climate(report)
            st.markdown(f"Suggested answers: **2.01 {wra.CLIMATE_LEVELS[sug['2.01']]}** "
                        f"(High from 40% of Sri Lanka matched, Intermediate from 10%), "
                        f"**2.02 {wra.CLIMATE_LEVELS[sug['2.02']]}** (from the number of occupied cells).")
            if st.button("Use these answers"):
                s["wra_2.01"] = wra.CLIMATE_LEVELS[sug["2.01"]]
                s["wra_2.02"] = wra.CLIMATE_LEVELS[sug["2.02"]]
                st.rerun()
        st.caption("Question 2.01 in the HPWRA asks whether the species suits a tropical or subtropical "
                   "climate; here it is read as the climate match with Sri Lanka.")

    for number, title in wra.SECTIONS.items():
        qs = [q for q in wra.QUESTIONS if q[0].startswith(f"{number}.")]
        with st.expander(f"Section {number}: {title}", expanded=number == 1):
            for code, text, yes, no in qs:
                st.radio(f"**{code}** {text}", _options(code), key=f"wra_{code}", horizontal=True,
                         help=_points_hint(code, yes, no))

    answers = _answers()
    result = wra.score(answers)
    with summary:
        _summary(s.species, answers, result)

    if st.button("Clear all answers"):
        for code, *_ in wra.QUESTIONS:
            s.pop(f"wra_{code}", None)
        st.rerun()
    st.caption("Question wording and points: published HPWRA assessments (plantpono.org). The climate "
               "multiplier and the remaining scoring rules were reconstructed from 196 published HPWRA "
               "assessments, 194 of which they reproduce exactly. The HPWRA's secondary screen for the "
               "'evaluate' band is not included.")
