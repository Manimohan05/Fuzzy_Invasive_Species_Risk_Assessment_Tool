"""Published results page: the paper's results, whether the tool reproduces them,
and how the models do on plants that are not in the paper."""

import streamlit as st

from invasive_risk.analysis import paper_agreement
from app_pages.common import goto, page_header
from invasive_risk.fuzzy_model import LABELS
from invasive_risk.evaluation import NEW_PLANTS, new_plant_test, paper_fit
from invasive_risk.paper_data import EXISTING_DETAILS_DATA


@st.cache_data(show_spinner=False)
def _paper_fit():
    return paper_fit()


@st.cache_data(show_spinner=False)
def _new_plant_test():
    return new_plant_test()


def _reproduction():
    st.markdown("## Does this tool reproduce the paper?")
    with st.spinner("Trying every possible set of ratings for each species…"):
        rows = _paper_fit()
    n = len(rows)
    done = sum(r["Results reproduced (of 6)"] for r in rows)
    st.markdown(
        "The paper gives six model results for each species (Tables 3, 4, 6, 7, 9 and 10) and its "
        "dispersal level, but not its VRS, SGR, HA and NMD ratings. So every possible set of ratings "
        "was tried, to see whether one gives the published results.")
    for col, (label, value) in zip(st.columns(4), [
            ("Model I species", sum(r["Model I"] for r in rows)), ("Model II species", sum(r["Model II"] for r in rows)),
            ("Model III species", sum(r["Model III"] for r in rows)), ("All three at once", sum(r["All models"] for r in rows))]):
        col.metric(label, f"{value} of {n}")
    st.markdown(
        f"At best, **{done} of {6 * n}** published results are reproduced. Most of the rest cannot be: as printed, "
        "Model I (Mean) and Model III (At least half) always give the same level, yet the paper's "
        "tables differ between them for 14 species.")
    with st.expander("Show each species"):
        st.dataframe([{k: ("Yes" if v else "No") if isinstance(v, bool) else v for k, v in r.items()}
                      for r in rows], hide_index=True, width="stretch")
    st.caption("A fit means the tool and the paper are consistent. It does not recover the real ratings, "
               "because many sets fit most species.")


def _new_plants():
    st.markdown("## How do the models do on other plants?")
    t = _new_plant_test()
    st.markdown(
        f"The models were run on **{t['n']} plants that are not in the paper**, of which {t['weeds']} are "
        "recorded as weeds elsewhere. The measure is the AUC: the chance that a weed is rated above a "
        "non-weed. 0.5 is no better than chance, and 1 is perfect.")
    st.dataframe([{**r, "AUC": f"{r['AUC']:.2f}"} for r in t["summary"]], hide_index=True, width="stretch")
    st.markdown("The models separate the two groups moderately. Use them to support a fuller "
                "assessment, not to replace one.")
    st.caption("Inputs were approximated from yes/no answers in published Hawaii-Pacific weed risk assessments "
               "(Plant Pono, plantpono.org), and seeds per fruit, which they do not give, was set to 50. With real "
               "measurements the figures could differ. The intervals are 95% bootstrap intervals.")
    with open(NEW_PLANTS, "rb") as f:
        st.download_button(f"Download the {t['n']} plants (CSV)", f.read(), file_name="new_plants.csv",
                           mime="text/csv", help="Ready to upload on the Batch assessment page.")


def render():
    page_header("Published results",
                "Model II results and Sri Lanka's National Risk Assessment (NRA) levels, as reported "
                "in the paper (Tables 6 and 7), and two checks of this tool.")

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
        "publish each species' inputs, so they cannot be recomputed directly."
    )

    _reproduction()
    _new_plants()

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
