"""Input page: biological traits, uncertain ranges, several experts, rating guide."""

import streamlit as st

from invasive_risk.analysis import LINGUISTIC_KEYS, central_label
from app_pages.common import (
    DEFAULT_INPUTS,
    combined_expert_labels,
    goto,
    run_assessment,
)
from invasive_risk.fuzzy_model import DEFAULT_HAMACHER_P, LABELS, MODEL_NAMES
from invasive_risk.rating_guide import GUIDE_STATUS, LDD_GUIDE, LEVEL_GUIDE, NUMERIC_GUIDE

FACTOR_LABELS = {
    "vrs": "Vegetative Reproduction Strength (VRS)",
    "sgr": "Seed Germination Requirement (SGR)",
    "ha": "Human Activity Influence (HA)",
    "nmd": "Natural & Man-made Disturbance (NMD)",
}
MODES = ["One rating per factor", "Several experts"]


def _level_help(key):
    g = LEVEL_GUIDE[key]
    lines = [g["intro"], ""] + [f"- **{lab}**: {txt}" for lab, txt in g["levels"].items()]
    return "\n".join(lines)


def _rating_guide():
    with st.expander("Rating guide: what each level means"):
        st.caption(GUIDE_STATUS)
        tabs = st.tabs([LEVEL_GUIDE[k]["title"] for k in LINGUISTIC_KEYS] + ["Long-distance dispersal (0–10)"])
        for tab, key in zip(tabs, LINGUISTIC_KEYS):
            with tab:
                st.markdown(LEVEL_GUIDE[key]["intro"])
                st.dataframe([{"Level": lab, "Description": txt}
                              for lab, txt in LEVEL_GUIDE[key]["levels"].items()],
                             width="stretch", hide_index=True)
        with tabs[-1]:
            st.dataframe([{"Score": k, "Description": v} for k, v in LDD_GUIDE.items()],
                         width="stretch", hide_index=True)


def _single_ratings(prev, ranges):
    st.caption(("Drag the two ends apart if you are unsure: the result page then shows every "
                 "risk level the range can produce."))
    out = {}
    for key in LINGUISTIC_KEYS:
        lo, hi = ranges.get(key, (prev.get(key, "Medium"),) * 2)
        out[key] = st.select_slider(FACTOR_LABELS[key], options=LABELS, value=(lo, hi),
                                    help=_level_help(key), key=f"range_{key}")
    return out


def _expert_ratings(prev):
    s = st.session_state
    st.caption("One row per expert. The ratings for each factor are combined with the LOWA operator "
               "(an extension of the paper, which does not say how to combine several experts' ratings).")
    rows = s.experts or [
        {"Expert": f"Expert {i}", **{k.upper(): prev.get(k, "Medium") for k in LINGUISTIC_KEYS}}
        for i in (1, 2, 3)
    ]
    col_cfg = {"Expert": st.column_config.TextColumn("Expert", required=True)}
    for key in LINGUISTIC_KEYS:
        col_cfg[key.upper()] = st.column_config.SelectboxColumn(
            key.upper(), options=LABELS, required=True, help=LEVEL_GUIDE[key]["title"])
    edited = st.data_editor(rows, column_config=col_cfg, num_rows="dynamic", width="stretch",
                            hide_index=True, key="experts_editor")
    quantifier = st.radio(
        "Combine the experts' ratings with", ["Mean", "Most"], horizontal=True,
        index=["Mean", "Most"].index(s.experts_quantifier),
        help="Mean: every expert counts equally. Most: follows what most experts agree on, "
             "giving less weight to the most extreme rating.")
    complete = [r for r in edited if all(r.get(k.upper()) for k in LINGUISTIC_KEYS)]
    if complete:
        combined = combined_expert_labels(complete, quantifier)
        st.markdown("**Combined ratings:** " + " · ".join(f"{k.upper()} = {v}" for k, v in combined.items()))
    else:
        combined = None
        st.warning("Add at least one expert with all four ratings.")
    return edited, quantifier, combined


def render():
    s = st.session_state
    st.markdown(f"""
    <div class="page-header">
      <div class="eyebrow">Step 2 of 3</div>
      <h1>Enter biological traits</h1>
      <p class="lede">Model: <strong>{MODEL_NAMES[s.model]}</strong></p>
    </div>
    """, unsafe_allow_html=True)

    prev = {**DEFAULT_INPUTS, **s.user_inputs}  # keep earlier values when editing
    species = st.text_input("Species name (optional)", value=s.species,
                            help="Shown on the results page and in the downloadable reports.")

    col1, col2 = st.columns([1, 1], gap="large")
    with col1:
        st.markdown("### Dispersal factors")
        st.caption("How effectively the seeds spread")
        sf = st.number_input("Seeds per fruit (SF)", min_value=0.0, max_value=100000.0,
                             value=float(prev["sf"]), step=10.0, help=NUMERIC_GUIDE["sf"])
        asr = st.number_input("Annual seed rain / m² (ASR)", min_value=0.0, max_value=1e7,
                              value=float(prev["asr"]), step=1000.0, help=NUMERIC_GUIDE["asr"])
        via = st.number_input("Seed viability, months (VIA)", min_value=0.0, max_value=2000.0,
                              value=float(prev["via"]), step=1.0, help=NUMERIC_GUIDE["via"])
        ldd = st.slider("Long-distance dispersal (LDD)", min_value=0.0, max_value=10.0,
                        value=float(prev["ldd"]), step=0.5,
                        help="\n".join(f"- **{k}**: {v}" for k, v in LDD_GUIDE.items()))

    with col2:
        st.markdown("### Main risk factors")
        mode = st.radio("How are the ratings given?", MODES, index=MODES.index(s.input_mode),
                        horizontal=True)
        if mode == MODES[0]:
            ranges = _single_ratings(prev, s.ranges)
            experts = quantifier = combined = None
        else:
            experts, quantifier, combined = _expert_ratings(prev)
            ranges = None

    _rating_guide()

    with st.expander("Advanced settings"):
        hamacher_p = st.slider(
            "Hamacher t-norm parameter p", min_value=0.0, max_value=1.0,
            value=float(s.hamacher_p), step=0.05,
            help="Used to combine the four dispersal memberships (Eq. 10). The paper only requires "
                 f"0 ≤ p ≤ 1 and does not state the value it used; this tool defaults to {DEFAULT_HAMACHER_P}.")
        model3_q = st.radio(
            "Model III quantifier", ["At least half", "Most"],
            index=["At least half", "Most"].index(s.model3_quantifier), horizontal=True,
            disabled=s.model != "III",
            help="Only used by Model III. The paper found 'At least half' the most appropriate.")
        monotone = st.checkbox(
            "Monotone correction (extension, not in the paper)", value=s.monotone,
            help="In the paper's model, raising a trait can lower the risk: crossing a dispersal "
                 "category boundary (e.g. seeds per fruit 200 → 201), or raising dispersal or VRS in "
                 "Model II, which can switch its quantifier. The correction uses the highest risk the "
                 "model gives for any inputs at or below yours, so a higher trait never gives a lower "
                 "risk. It only ever raises a result. See the Model analysis page.")

    st.divider()
    col1, _, col3 = st.columns([1, 2, 1.4])
    with col1:
        if st.button("Back", width="stretch"):
            goto("models")
    with col3:
        submitted = st.button("Calculate risk", width="stretch", type="primary",
                              disabled=mode == MODES[1] and not combined)

    if submitted:
        labels, new_ranges = {}, {}
        if mode == MODES[0]:
            for key, (lo, hi) in ranges.items():
                labels[key] = central_label(lo, hi)
                if lo != hi:
                    new_ranges[key] = (lo, hi)
            s.experts = None
        else:
            labels = combined
            s.experts = [dict(r) for r in experts]
            s.experts_quantifier = quantifier
        s.input_mode = mode
        s.ranges = new_ranges
        s.user_inputs = {"sf": sf, "asr": asr, "via": via, "ldd": ldd, **labels}
        s.hamacher_p = hamacher_p
        s.model3_quantifier = model3_q
        s.monotone = monotone
        s.species = species.strip()
        run_assessment()
        goto("results")
