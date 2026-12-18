"""Evidence from outside the paper's model, shared by the results and WRA pages:
the climate match with Sri Lanka (climate.py)."""

import streamlit as st

from app_pages.common import show_chart
from invasive_risk import climate
from invasive_risk.charts import climate_map_chart


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def climate_report(name):
    return climate.climate_match(name)


def climate_key(species):
    return f"climate::{species.lower()}"


def run_climate(species):
    """Look the species up (cached) and keep the result in the session."""
    with st.spinner("Reading GBIF's maps of where the species is recorded…"):
        st.session_state[climate_key(species)] = climate_report(species)


def climate_section(species, heading=True, button_key="climate_btn"):
    s = st.session_state
    if heading:
        st.markdown("## Climate match with Sri Lanka")
    st.caption("Whether Sri Lanka's climate falls within the range of climates where the species is "
               "recorded (GBIF records outside Sri Lanka, six WorldClim variables, BIOCLIM envelope from "
               "the 1st to the 99th percentile). The paper's model has no climate input, so this is "
               "separate evidence and does not change the risk level.")
    if not species:
        st.info("Enter the species name on the Input data page to check its climate.")
        return None
    key = climate_key(species)
    if key not in s:
        if st.button(f"Check the climate match for {species}", key=button_key,
                     help="Sends only the species name to the public GBIF API (api.gbif.org). "
                          "Takes a few seconds."):
            run_climate(species)
            st.rerun()
        return None
    report, problem = s[key]
    if problem:
        st.warning(problem)
        return None
    name = report["name"]
    msg = (f"**{report['match']:.0%}** of Sri Lanka's land has a climate inside the range where "
           f"*{name['scientific']}* is recorded (all six variables); **{report['near']:.0%}** if one "
           f"variable may fall outside. Based on {report['cells']:,} occupied grid cells from "
           f"{report['total']:,} GBIF records.")
    (st.warning if report["match"] >= 0.4 else st.info)(msg)
    col1, col2 = st.columns([1, 1.6], gap="large")
    with col1:
        show_chart(climate_map_chart(report["map"], dark=s.dark_mode), stretch=False)
    with col2:
        st.dataframe(report["variables"], hide_index=True, width="stretch",
                     column_order=["Variable", "Unit", "Species range", "Sri Lanka", "Sri Lanka inside"])
        st.caption("Data: WorldClim 2.1, 10-minute resolution (Fick & Hijmans 2017, CC BY 4.0); "
                   "occurrence maps from GBIF (gbif.org). Records may include planted specimens and "
                   "are uneven in coverage, so read this as a guide, not a prediction.")
    return report
