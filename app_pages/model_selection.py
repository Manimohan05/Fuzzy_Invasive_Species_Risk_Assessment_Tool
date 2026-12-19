"""Model selection page."""

import streamlit as st

from app_pages.common import goto


def render():
    st.markdown("""
    <div class="page-header">
      <div class="eyebrow">Step 1 of 3</div>
      <h1>Choose a model</h1>
      <p class="lede">Model II is recommended: in the paper it matched the expert ratings of
      Sri Lanka's National Risk Assessment (NRA) more closely than Models I and III.</p>
    </div>
    """, unsafe_allow_html=True)

    MODEL_CARDS = [
        ("I", "Model I: LOWA, equal weights", """
            **Equal importance**

            - Treats the four main risk factors as equally important
            - Aggregates them with the LOWA operator and the "Mean" quantifier

            **Use when:** you want a simple baseline to compare against
            """),
        ("II", "Model II: LWA, expert weights", """
            **Expert weighting**

            - Importance weights from three plant-science experts (Table 5):
              Dispersal Very High, VRS Very High, SGR Medium, MIS High
            - Within MIS: human activities (HA) High, disturbances (NMD) Medium
            - Quantifier chosen automatically from the dispersal and VRS levels
            - Closest agreement with expert NRA ratings in the paper

            **Use when:** you need the paper's recommended result
            """),
        ("III", "Model III: weighted MLIOWA", """
            **Expert weighting, majority-guided**

            - Same Table 5 weights, turned into order-inducing values (Table 8)
            - Weighted majority guided linguistic IOWA operator
            - "At least half" quantifier by default (the paper's preferred choice).
              With it, the result is always the same as Model I's

            **Use when:** comparing models. In the paper it rated two
            non-invasive species Medium, where Model II gave Low.
            """),
    ]
    chosen = None
    for col, (key, title, body) in zip(st.columns(3, gap="large"), MODEL_CARDS):
        with col:
            tag = '<span class="tag">Recommended</span>' if key == "II" else ""
            # Equal-height cards: the text area stretches, so the buttons line up at the bottom
            with st.container(border=True, key=f"modelcard_{key}"):
                with st.container(key=f"modelbody_{key}"):
                    st.markdown(f'<div class="model-title">{title}{tag}</div>', unsafe_allow_html=True)
                    st.markdown(body)
                if st.button(f"Use Model {key}", key=f"btn_model{key}", width="stretch",
                             type="primary" if key == "II" else "secondary"):
                    chosen = key

    if chosen:
        st.session_state.model = chosen
        goto("inputs")

    st.divider()
    col1, col2 = st.columns([1, 4], gap="large")
    with col1:
        if st.button("Back", width="stretch"):
            goto("home")
