"""Batch page: assess a CSV of species, and validate against known risk levels."""

import streamlit as st

from invasive_risk.analysis import batch_assess, rows_to_csv, template_csv, validation_report
from app_pages.common import goto, page_header


def _validation(text, p, monotone):
    report, problem = validation_report(text, p, monotone)
    st.markdown("## Validation against your known risk levels")
    if problem:
        st.info(problem)
        return
    st.markdown(f"Compared on **{report['n']}** species with valid inputs and a known level"
                + (f" ({report['skipped']} row(s) skipped)." if report["skipped"] else "."))
    st.dataframe(report["summary"], width="stretch", hide_index=True)
    st.caption("Bias above zero means the model rates species higher than your reference; below zero, "
               "lower. Weighted kappa (quadratic) counts near-misses as partly right: 1 is perfect, 0 is "
               "chance. With few species, one disagreement moves these figures a lot. To fit the "
               "importance weights to these species, use Model analysis → Calibration.")
    if report["mismatches"]:
        with st.expander(f"Species where at least one model differs from the reference ({len(report['mismatches'])})"):
            st.dataframe(report["mismatches"], width="stretch", hide_index=True)
    with st.expander("Which Hamacher parameter p fits your data best?"):
        st.caption("Exact matches for each model as p changes. The paper does not state its p, so this "
                   "shows whether a different value fits your reference better. Choosing p this way on "
                   "a small set risks over-fitting: confirm it on species you did not use.")
        st.dataframe(report["p_sweep"], width="stretch", hide_index=True)
    st.download_button("Download validation summary (CSV)", rows_to_csv(report["summary"]),
                       file_name="validation_summary.csv", mime="text/csv")


def render():
    page_header("Batch assessment", eyebrow="Many species at once", lede=
                "Upload a CSV file with one species per row. Every row is assessed with Models I, II "
                "and III, and the results can be downloaded as a CSV file. Add an optional "
                "<code>nra</code> column with each species' known risk level to check how well the "
                "models agree with it, for example on species from another country.")

    st.markdown("""
    **Columns:** `species, sf, asr, via, ldd, vrs, sgr, ha, nmd` and optionally `nra`

    - `sf`, `asr`, `via`, `ldd`: numbers (seeds per fruit, annual seed rain per m², seed viability in
      months, long-distance dispersal on 0–10)
    - `vrs`, `sgr`, `ha`, `nmd`, `nra`: risk labels, either in full (e.g. `Very High`) or abbreviated
      (`U, VL, L, M, H, VH, EH`)
    """)
    st.download_button("Download a template CSV", template_csv(), file_name="batch_template.csv",
                       mime="text/csv")

    batch_p = st.slider("Hamacher parameter p", 0.0, 1.0, float(st.session_state.hamacher_p), 0.05,
                        help="Used for every row. The paper does not state its value.")
    monotone = st.checkbox("Monotone correction (extension)", value=st.session_state.monotone,
                           help="See Input data → Advanced settings, or the Model analysis page.")
    upload = st.file_uploader("Upload CSV", type=["csv"])

    if upload is not None:
        raw = upload.getvalue()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
        rows, problem = batch_assess(text, batch_p, monotone)
        if problem:
            st.error(problem)
        else:
            bad = [r for r in rows if r["error"]]
            ok = len(rows) - len(bad)
            st.success(f"Assessed {ok} of {len(rows)} row(s).")
            if bad:
                st.warning(f"{len(bad)} row(s) could not be assessed; see the error column.")
            st.dataframe(rows, width="stretch", hide_index=True)
            st.download_button("Download results CSV", rows_to_csv(rows),
                               file_name="batch_results.csv", mime="text/csv")
            if "nra" in rows[0]:
                _validation(text, batch_p, monotone)

    st.divider()
    if st.button("Back to home"):
        goto("home")
