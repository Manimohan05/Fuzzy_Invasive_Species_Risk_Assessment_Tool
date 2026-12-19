"""Invasive alien plant risk assessment: Streamlit entry point.

Page setup, navigation and the sidebar. The pages are in app_pages/; the
models and every calculation are in the invasive_risk package, which does not
depend on Streamlit.
"""

import html
from pathlib import Path

import streamlit as st

from app_pages import (
    batch_assessment,
    contact,
    home,
    input_data,
    method,
    model_analysis,
    model_selection,
    published_results,
    results,
    weed_risk_assessment,
)
from app_pages.common import PAGES, init_state
from invasive_risk.fuzzy_model import MODEL_NAMES

REPO = "https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool"

st.set_page_config(
    page_title="Invasive Plant Risk Assessment | Fuzzy Linguistic Model",
    layout="wide",
    page_icon=":material/eco:",
    initial_sidebar_state="auto",  # open on laptops, collapsed on phones
    menu_items={
        "Get help": f"{REPO}#readme",
        "Report a bug": f"{REPO}/issues",
        "About": "Risk assessment of invasive alien plant species in Sri Lanka with the fuzzy "
                 "linguistic models of Peiris, Chakraverty, Perera and Ranwala (Applied Soft "
                 "Computing 59, 2017).",
    },
)

# Styles live in assets/styles.css (light theme variables, cards, risk badges)
_ASSETS = Path(__file__).parent / "assets"
st.markdown(f"<style>{(_ASSETS / 'styles.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

init_state()

# Streamlit cannot add a class to <body>, so dark mode overrides the CSS
# variables and the main Streamlit containers directly.
if st.session_state.dark_mode:
    st.markdown(f"<style>{(_ASSETS / 'dark.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# Built-in multipage navigation: every page has its own URL, so the browser's
# Back button works and pages can be bookmarked or linked.
PAGES.update({
    "home": st.Page(home.render, title="Home", icon=":material/home:", url_path="home", default=True),
    "models": st.Page(model_selection.render, title="Model selection", icon=":material/tune:",
                      url_path="model-selection"),
    "inputs": st.Page(input_data.render, title="Input data", icon=":material/edit_note:", url_path="input-data"),
    "results": st.Page(results.render, title="Results", icon=":material/analytics:", url_path="results"),
    "batch": st.Page(batch_assessment.render, title="Batch assessment", icon=":material/table_view:",
                     url_path="batch-assessment"),
    "wra": st.Page(weed_risk_assessment.render, title="Weed risk assessment", icon=":material/checklist:",
                   url_path="weed-risk-assessment"),
    "analysis": st.Page(model_analysis.render, title="Model analysis", icon=":material/science:",
                        url_path="model-analysis"),
    "method": st.Page(method.render, title="Method and equations", icon=":material/functions:",
                      url_path="method"),
    "existing": st.Page(published_results.render, title="Published results", icon=":material/menu_book:",
                        url_path="published-results"),
    "contact": st.Page(contact.render, title="Contact", icon=":material/mail:", url_path="contact"),
})
pg = st.navigation(
    {
        "Assess": [PAGES["home"], PAGES["models"], PAGES["inputs"], PAGES["results"]],
        "More": [PAGES["batch"], PAGES["wra"], PAGES["method"], PAGES["analysis"], PAGES["existing"],
                 PAGES["contact"]],
    },
    position="sidebar",
)

# A shared result link must be loaded before the sidebar shows the current assessment
if pg.url_path == "results":
    results.load_from_link(show_errors=False)

with st.sidebar:
    _res = st.session_state.results
    _risk = html.escape(_res["risk"]) if _res else "Not assessed yet"
    st.markdown(f"""
    <div class="sidebar-summary">
      <div class="sidebar-label">Current assessment</div>
      <div class="sidebar-row"><span>Model</span><strong>{html.escape(MODEL_NAMES[st.session_state.model])}</strong></div>
      <div class="sidebar-row"><span>Risk level</span><strong>{_risk}</strong></div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    dark_mode = st.toggle("Dark mode", value=st.session_state.dark_mode, key="theme_toggle")
    if dark_mode != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_mode
        st.rerun()

    st.divider()
    st.markdown('<div class="sidebar-label">Resources</div>', unsafe_allow_html=True)
    st.markdown(f"""
    - [Research paper (ResearchGate)](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)
    - [Source code (GitHub)]({REPO})
    """)
    st.markdown("""
    <div class="sidebar-footer">
    Version 2.0 · Based on Peiris et al., <i>Applied Soft Computing</i> 59 (2017)
    </div>
    """, unsafe_allow_html=True)

pg.run()
