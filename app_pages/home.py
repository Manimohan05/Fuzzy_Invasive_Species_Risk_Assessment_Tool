"""Home page: what the tool does and how to start."""

import streamlit as st

from app_pages.common import RISK_COLORS, RISK_MEANINGS, goto
from invasive_risk.fuzzy_model import LABELS

PAPER_URL = ("https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_"
             "Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species")


def _risk_scale_table():
    rows = "".join(
        f'<tr><td><span class="scale-dot" style="background:{RISK_COLORS[i]}"></span>{lab}</td>'
        f'<td>{RISK_MEANINGS[i]}</td></tr>'
        for i, lab in enumerate(LABELS))
    return (f'<div class="plain-table-wrap"><table class="plain-table"><tr><th>Level</th>'
            f'<th>Meaning</th></tr>{rows}</table></div>')


def render():
    lede = ("Estimate how likely an introduced plant species is to become invasive, from its dispersal "
            "traits and expert ratings, using the fuzzy linguistic models of Peiris, Chakraverty, Perera "
            "and Ranwala (<i>Applied Soft Computing</i>, 2017).")
    st.markdown(f"""
    <div class="page-header">
      <div class="eyebrow">Fuzzy linguistic risk assessment</div>
      <h1>Invasive alien plant species risk</h1>
      <p class="lede">{lede}</p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("Start an assessment", width="stretch", type="primary"):
            goto("models")
    with c2:
        if st.button("Assess a CSV file", width="stretch"):
            goto("batch")
    with c3:
        if st.button("Published results", width="stretch"):
            goto("existing")
    with c4:
        if st.button("Method and equations", width="stretch"):
            goto("method")

    st.markdown("## How it works")
    steps = [
        ("1", "Choose a model",
         "Model II, which uses expert importance weights, is recommended. Models I and III are "
         "available for comparison."),
        ("2", "Enter the traits",
         "Four measured dispersal traits, and four ratings on a seven-level scale. Ratings can be "
         "given as a range, or by several experts."),
        ("3", "Review the result",
         "A risk level with the full calculation, a comparison of the models, a sensitivity check "
         "and a PDF report."),
    ]
    for col, (num, title, text) in zip(st.columns(3, gap="medium"), steps):
        with col:
            st.markdown(f"""
            <div class="step-card">
              <div class="step-num">{num}</div>
              <div class="step-title">{title}</div>
              <div class="step-text">{text}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("## What is assessed")
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("""
        **Dispersal** (measured values)

        | Code | Trait |
        |---|---|
        | SF | Seeds per fruit |
        | ASR | Annual seed rain per m² |
        | VIA | Seed viability, in months |
        | LDD | Long-distance dispersal, 0 to 10 |
        """)
    with col2:
        st.markdown("""
        **Main risk factors** (rated Unlikely to Extremely High)

        | Code | Factor |
        |---|---|
        | VRS | Vegetative reproduction strength |
        | SGR | Seed germination requirement |
        | HA | Human activities that spread the species |
        | NMD | Natural and man-made disturbances |
        """)

    st.markdown("## Risk levels")
    st.markdown(_risk_scale_table(), unsafe_allow_html=True)

    with st.expander("About invasive alien plant species"):
        st.markdown("""
        Invasive alien plants are species introduced outside their natural range that spread,
        displace native species, reduce crop yields and are costly to control. Identifying them
        early, before they establish, is far cheaper than managing an invasion.
        """)

    with st.expander("About the models"):
        st.markdown(f"""
        All three models first combine the four dispersal traits into a dispersal level, using
        membership functions and the Hamacher intersection. They then aggregate the dispersal level
        with VRS, SGR and man's influence (HA and NMD):

        - **Model I (LOWA):** the four factors count equally.
        - **Model II (LWA):** expert importance weights. In the paper it matched Sri Lanka's
          National Risk Assessment most closely, and it is the recommended model.
        - **Model III (weighted MLIOWA):** the same weights with a majority-guided operator. In the
          paper it separated non-invasive species less well.

        Source: [the paper on ResearchGate]({PAPER_URL}) ·
        [source code on GitHub](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool)
        """)
