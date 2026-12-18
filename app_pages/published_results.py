"""Existing Data page: the paper's reported results and how well they agree."""

import streamlit as st

from invasive_risk.analysis import paper_agreement
from app_pages.common import goto, page_header
from invasive_risk.fuzzy_model import LABELS
from invasive_risk.paper_data import EXISTING_DETAILS_DATA


def render():
    page_header("Published results",
                "Model II results and Sri Lanka's National Risk Assessment (NRA) levels, as reported "
                "in the paper (Tables 6 and 7).")

    st.markdown("## How often Model II matched the NRA")
    summary = paper_agreement(EXISTING_DETAILS_DATA)
    cols = st.columns(len(summary))
    for col, row in zip(cols, summary):
        with col:
            st.metric(row["Dataset"], f"{row['Model II = NRA']} of {row['Species']} match",
                      help=f"{row['Within one level']} of {row['Species']} are within one level.")
    st.dataframe(summary, width="stretch", hide_index=True)
    st.caption(
        "The test species (Table 6) were used to build the model, so their agreement is expected "
        "to be high. The validation species (Table 7) are the fairer check. The paper does not "
        "publish each species' inputs, so these results cannot be recomputed here."
    )

    st.markdown("## Browse the species")
    col1, col2 = st.columns([2, 1])
    with col1:
        search_text = st.text_input(
            "Search",
            placeholder="Search by species name, Model II, or NRA",
        ).strip().lower()
    with col2:
        risk_filter = st.selectbox("Model II risk", ["All"] + LABELS)

    filtered_rows = []
    for row in EXISTING_DETAILS_DATA:
        if risk_filter != "All" and row["Model II"] != risk_filter:
            continue
        if search_text and not any(
            search_text in v.lower() for v in (row["Invasive species"], row["Model II"], row["NRA"])
        ):
            continue
        filtered_rows.append({
            "Invasive species": row["Invasive species"],
            "Dataset": row["Dataset"],
            "Category": row["Category"],
            "Model II": row["Model II"],
            "NRA": row["NRA"],
            "Match": "Yes" if row["Model II"] == row["NRA"] else "No",
        })

    st.caption(f"Showing {len(filtered_rows)} of {len(EXISTING_DETAILS_DATA)} records")
    st.dataframe(filtered_rows, width="stretch", hide_index=True)
    if not filtered_rows:
        st.warning("No matching records found. Try a broader search or reset the filters.")

    st.divider()
    col1, _, col3 = st.columns([1, 2, 1.4])
    with col1:
        if st.button("Back to home", width="stretch"):
            goto("home")
    with col3:
        if st.button("Start an assessment", width="stretch", type="primary"):
            goto("models")
