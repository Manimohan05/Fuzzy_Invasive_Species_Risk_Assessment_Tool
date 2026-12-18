"""Invasive Species Risk Assessment dashboard (Streamlit entry point).

Pages live in app_pages/, the models in fuzzy_model.py, and the analysis
helpers in analysis.py.
"""

import html
from pathlib import Path

import streamlit as st

from app_pages import analysis_page, batch, contact, existing, home, inputs, models, results
from app_pages.common import PAGES, init_state
from fuzzy_model import MODEL_NAMES

st.set_page_config(
    page_title="Invasive Species Risk Assessment",
    layout="wide",
    page_icon=":material/eco:",
    initial_sidebar_state="expanded",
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
    "models": st.Page(models.render, title="Model selection", icon=":material/tune:", url_path="models"),
    "inputs": st.Page(inputs.render, title="Input data", icon=":material/edit_note:", url_path="inputs"),
    "results": st.Page(results.render, title="Results", icon=":material/analytics:", url_path="results"),
    "batch": st.Page(batch.render, title="Batch assessment", icon=":material/table_view:", url_path="batch"),
    "analysis": st.Page(analysis_page.render, title="Model analysis", icon=":material/science:",
                        url_path="analysis"),
    "existing": st.Page(existing.render, title="Published results", icon=":material/menu_book:", url_path="existing"),
    "contact": st.Page(contact.render, title="Contact", icon=":material/mail:", url_path="contact"),
})
pg = st.navigation(
    {
        "Assess": [PAGES["home"], PAGES["models"], PAGES["inputs"], PAGES["results"]],
        "More": [PAGES["batch"], PAGES["analysis"], PAGES["existing"], PAGES["contact"]],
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
    st.markdown("""
    - [Research paper (ResearchGate)](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)
    - [Source code (GitHub)](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool)
    """)
    st.markdown("""
    <div class="sidebar-footer">
    Version 2.0 · Based on Peiris et al., <i>Applied Soft Computing</i> 59 (2017)
    </div>
    """, unsafe_allow_html=True)

pg.run()
