"""Results page: risk level, uncertainty, calculation steps, comparison, downloads."""

import html
from urllib.parse import urlencode

import streamlit as st

from invasive_risk.companion_dispersal import companion_dispersal
from invasive_risk.analysis import (
    INPUT_NAMES,
    LINGUISTIC_KEYS,
    compare_models,
    hamacher_sensitivity,
    linguistic_sensitivity,
    markdown_report,
    numeric_sensitivity,
    range_outcomes,
    rows_to_csv,
    stability,
)
from app_pages.climate_section import climate_section
from app_pages.common import (
    decode_assessment,
    encode_assessment,
    goto,
    page_header,
    reset_assessment,
    risk_badge_html,
    show_chart,
    run_assessment,
)
from invasive_risk.charts import FACTORS, legend_html, membership_chart
from invasive_risk.fuzzy_model import LABEL_INDEX, MAIN_FACTOR_WEIGHTS, MIS_SUB_WEIGHTS, MODEL_NAMES
from invasive_risk.pdf_report import pdf_report
from invasive_risk import griis
from invasive_risk.research import expert_envelope, expert_type2, management_options


# ---------------------------------------------------------------------------
# Loading from a shared link
# ---------------------------------------------------------------------------
def load_from_link(show_errors=True):
    """If the URL holds an assessment different from the current one, run it.

    The main script calls this before drawing the sidebar (quietly), so the
    sidebar summary is right on a shared link; render() calls it again to show
    any error.
    """
    s = st.session_state
    params = st.query_params.to_dict()
    if "sf" not in params:
        return
    if s.results and s.user_inputs and encode_assessment() == params:
        return
    try:
        state = decode_assessment(params)
    except ValueError as e:
        if show_errors:
            st.error(f"This link could not be opened: {e}.")
        return
    for k, v in state.items():
        s[k] = v
    s.experts = None
    run_assessment()


def _share_url(query):
    base = None
    try:
        base = st.context.url.split("?")[0]
    except Exception:  # older Streamlit or no browser context (tests)
        pass
    return f"{base}?{urlencode(query)}" if base else None


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------
def _uncertainty(inputs, res, q3):
    s = st.session_state
    if not s.ranges:
        return None
    out = range_outcomes(inputs, s.ranges, res["model"], res["hamacher_p"], q3, monotone=st.session_state.monotone)
    st.markdown("## Uncertainty from your ranges")
    varied = ", ".join(f"{INPUT_NAMES[k]}: {s.ranges[k][0]} to {s.ranges[k][1]}" for k in out["varied"])
    st.markdown(f"You gave a range for {varied}. The headline uses the middle of each range "
                f"(halves rounded up, the precautionary choice).")
    rows = [{"Risk level": lab, "Combinations": n, "Share": f"{n / out['combinations']:.0%}"}
            for lab, n in out["counts"].items() if n]
    most = max(rows, key=lambda r: r["Combinations"])["Risk level"]
    if out["lowest"] == out["highest"]:
        st.success(f"All {out['combinations']} combinations give **{out['lowest']}**: "
                   "the uncertainty does not change the result.")
    else:
        msg = (f"Across the {out['combinations']} combinations the risk ranges from **{out['lowest']}** "
               f"to **{out['highest']}**, most often **{most}**.")
        if LABEL_INDEX[out["highest"]] > LABEL_INDEX[res["risk"]]:
            msg += f" Narrowing the ranges, or planning for **{out['highest']}**, would be the cautious step."
        st.warning(msg)
    st.dataframe(rows, width="stretch", hide_index=True)
    return out


def _experts_table():
    s = st.session_state
    if not s.experts:
        return
    st.markdown("## Experts' ratings")
    st.dataframe(s.experts, width="stretch", hide_index=True)
    combined = " · ".join(f"{k.upper()} = {s.user_inputs[k]}" for k in LINGUISTIC_KEYS)
    st.caption(f"Combined with LOWA ({s.experts_quantifier}): {combined}")
    env = expert_envelope(s.experts)
    if env:
        res = s.results
        t2 = expert_type2(s.experts)
        t2_ranges = {k: v["labels"] for k, v in t2.items() if v["labels"][0] != v["labels"][1]}

        def risk_range(ranges):
            if not ranges:
                return res["risk"], res["risk"]
            out = range_outcomes(s.user_inputs, ranges, res["model"], res["hamacher_p"],
                                 s.model3_quantifier, monotone=s.monotone)
            return out["lowest"], out["highest"]

        def fmt(lo_hi):
            lo, hi = lo_hi
            return lo if lo == hi else f"{lo} to {hi}"

        st.markdown("**How much the experts disagree**")
        st.dataframe([
            {"Factor": k.upper(),
             "Lowest to highest rating": fmt(env.get(k, (s.user_inputs[k], s.user_inputs[k]))),
             "Type-2 centroid": f"{t2[k]['interval'][0]:.2f} to {t2[k]['interval'][1]:.2f}",
             "Type-2 levels": fmt(t2[k]["labels"])}
            for k in LINGUISTIC_KEYS if k in t2
        ], hide_index=True, width="stretch")
        env_risk, t2_risk = risk_range(env), risk_range(t2_ranges)
        msg = (f"Risk across the type-2 levels: **{fmt(t2_risk)}**. Across every rating any expert gave: "
               f"**{fmt(env_risk)}**.")
        (st.success if env_risk[0] == env_risk[1] else st.warning)(msg)
        st.caption(
            "Extensions, not in the paper. Each expert's level is a triangular fuzzy set; at every point "
            "the type-2 set spans the experts' mean membership ± one standard deviation, and its centroid "
            "interval (Karnik–Mendel algorithm) is turned back into levels with the paper's Definition 2. "
            "It weighs how many experts chose each level, so one dissenting expert widens it less than "
            "the lowest-to-highest range (the envelope of a hesitant fuzzy linguistic term set).")


def _key_metrics(factors):
    names = ["Dispersal (DIS)", "Vegetative reproduction (VRS)", "Seed germination (SGR)",
             "Man's influence (MIS)"]
    for col, name, value in zip(st.columns(4), names, factors):
        with col:
            st.markdown(f"""
            <div class="result-metric">
            <div class="result-metric-label">{name}</div>
            <div class="result-metric-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)


def _inputs_summary(inputs):
    s = st.session_state

    def lab(k):
        if k in s.ranges:
            return f"{s.ranges[k][0]} to {s.ranges[k][1]} (middle: {inputs[k]})"
        return inputs[k]

    with st.expander("Show the entered biological traits", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Dispersal factors**")
            st.markdown(f"""
            - **Seeds per fruit (SF):** {inputs['sf']:g}
            - **Annual seed rain (ASR):** {inputs['asr']:,.0f} seeds/m²
            - **Seed viability (VIA):** {inputs['via']:g} months
            - **Long-distance dispersal (LDD):** {inputs['ldd']:g}
            """)
        with col2:
            st.markdown("**Main risk factors**")
            st.markdown(f"""
            - **Veg. Reproduction (VRS):** {lab('vrs')}
            - **Seed Germination (SGR):** {lab('sgr')}
            - **Human Activity (HA):** {lab('ha')}
            - **Disturbance (NMD):** {lab('nmd')}
            """)


_RECOMMENDATIONS = [
    ("success-card", "Low invasiveness potential",
     "This species shows minimal risk of becoming invasive. However:",
     ["Continue monitoring if environmental conditions change",
      "Review assessment if new biological data becomes available",
      "Consider economic and ecological value for potential use"]),
    ("warning-card", "Moderate invasiveness risk",
     "This species warrants careful monitoring and management:",
     ["Implement monitoring protocols in areas of introduction",
      "Document any population changes or range expansion",
      "Develop contingency management plans",
      "Consider restrictions on commercial distribution"]),
    ("danger-card", "High invasiveness risk",
     "This species requires urgent attention and preventive action:",
     ["Implement strict quarantine measures",
      "Prohibit import or cultivation",
      "If present, prioritize rapid eradication or containment",
      "Develop comprehensive management strategy",
      "Alert relevant environmental agencies"]),
]


def _recommendations(risk_idx):
    # Low covers Unlikely to Low, moderate is Medium, high is High and above,
    # matching the levels' meanings (High: "management recommended")
    css, title, intro, actions = _RECOMMENDATIONS[0 if risk_idx <= 2 else 1 if risk_idx == 3 else 2]
    items = "".join(f"<li>{a}</li>" for a in actions)
    st.markdown(f'<div class="{css}"><div class="card-title">{title}</div>{intro}<ul>{items}</ul></div>',
                unsafe_allow_html=True)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def _griis_datasets():
    return griis.griis_datasets()


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _invasion_history(name):
    try:
        datasets = _griis_datasets()
    except OSError as e:
        return None, f"GBIF could not be reached ({e}). Try again later."
    return griis.invasion_history(name, datasets=datasets)


def _invasion_elsewhere():
    s = st.session_state
    st.markdown("## Invasion history elsewhere")
    st.caption("Whether the species is already recorded as introduced or invasive in other countries, from "
               "the Global Register of Introduced and Invasive Species (GRIIS) on GBIF. A record of invasion "
               "elsewhere is the strongest single predictor in weed risk assessment, but the paper's model "
               "has no such input, so this is shown as separate evidence and does not change the risk level.")
    if not s.species:
        st.info("Enter the species name on the Input data page to look it up.")
        return
    key = f"griis::{s.species.lower()}"
    if key not in s:
        if st.button(f"Look up {s.species} in GRIIS", help="Sends only the species name to the public GBIF "
                     "API (api.gbif.org). Widespread species can take up to half a minute."):
            with st.spinner("Searching about 290 country checklists…"):
                s[key] = _invasion_history(s.species)
            st.rerun()
        else:
            return
    report, problem = s[key]
    if problem:
        st.warning(problem)
        return
    name = report["name"]
    if not report["rows"]:
        st.success(f"*{name['scientific']}* is not listed in any GRIIS checklist: no record of "
                   "introduction elsewhere was found. Absence from GRIIS is weak evidence, as coverage varies.")
        return
    msg = (f"*{name['scientific']}* ({name['family']}) is recorded as introduced in **{report['countries']}** "
           f"countries or regions, and as **invasive in {report['invasive']}** of them.")
    (st.warning if report["invasive"] else st.info)(msg)
    with st.expander(f"Show the {len(report['rows'])} GRIIS records"):
        st.dataframe(report["rows"], hide_index=True, width="stretch")
    st.caption("Source: GRIIS country checklists via GBIF (gbif.org). 'Not recorded' means the checklist "
               "does not mark the species as invasive, not that it is harmless there.")


def _second_dispersal(inputs, res):
    st.markdown("## Second opinion on dispersal")
    d = companion_dispersal(inputs["sf"], inputs["asr"], inputs["via"], inputs["ldd"])
    st.caption("The same authors published another dispersal model (Annals of Fuzzy Mathematics and "
               "Informatics, 2017). It adds the four traits up with importance weights, so one extreme "
               "trait cannot decide the result alone. It does not change the risk level.")
    main = res["dispersal"]
    rows = [{"Dispersal model": "This paper (used for the risk level)", "Score (0 to 100)": round(100 * main["score"]),
             "Level": main["label"]}]
    rows += [{"Dispersal model": f"Companion paper, {m}'s weights", "Score (0 to 100)": round(d["scores"][m]),
              "Level": d["levels"][m]} for m in d["scores"]]
    st.dataframe(rows, hide_index=True, width="stretch")
    gap = max(abs(LABEL_INDEX[lv] - LABEL_INDEX[main["label"]]) for lv in d["levels"].values())
    if gap >= 2:
        st.warning("The two dispersal models differ by two levels or more, so the dispersal level is "
                   "uncertain for this species. Check the four seed traits carefully.")


def _management(inputs, res, q3):
    st.markdown("## What could lower the risk")
    opt = management_options(inputs, res["model"], res["hamacher_p"], q3, monotone=st.session_state.monotone)
    st.caption("The species' own traits cannot be changed, but the human activities that spread it (HA) "
               "and the disturbances it exploits (NMD) can be managed. An extension, not in the paper.")
    if opt["options"]:
        st.dataframe(opt["options"], hide_index=True, width="stretch")
    elif LABEL_INDEX[opt["current"]] == 0:
        st.success("The risk is already at the lowest level.")
    else:
        st.info("Reducing human activity and disturbance alone does not lower the risk level for this "
                "species; its biological traits set the level.")
    worse = opt["worse_inputs"]
    if LABEL_INDEX[opt["if_worse"]] > LABEL_INDEX[opt["current"]]:
        st.warning(f"If human activity and disturbance both rose one level (to {worse['ha']} and "
                   f"{worse['nmd']}), the risk would rise to **{opt['if_worse']}**.")


@st.cache_data(show_spinner=False, max_entries=256)
def _membership_spec(factor, value, category, dark):
    return membership_chart(factor, value, category, dark).to_dict(validate=False)


def _calculation(res, inputs):
    mono = res.get("monotone")
    # Steps 1-3 show the paper's model; a monotone correction is step 5
    risk = mono["risk_original"] if mono else res["risk"]
    with st.expander("How this result was calculated", expanded=False):
        d = res["dispersal"]
        d_score = d.get("score_original", d["score"])
        d_label = d.get("label_original", d["label"])
        st.markdown("**1. Dispersal sub-model (Section 4)**")
        st.dataframe([
            {"Sub-factor": k, "Membership (Eqs. 2–5)": f"{d['raw'][k]:.4f}",
             f"After category {d['category']} adjustment": f"{d['adjusted'][k]:.4f}"}
            for k in ("SF", "ASR", "VIA", "LDD")
        ], hide_index=True, width="stretch")
        st.markdown(f"""
        - Dispersal category: **{d['category']}**
        - Hamacher intersection (p = {res['hamacher_p']:.2f}): **{d['intersection']:.4f}**
        - Dispersal score = 1 − intersection = **{d_score:.4f}** → **{d_label}** (Definition 2)
        {"- Raised to **" + d['label'] + "** by the monotone correction (step 5); steps 2 and 3 use it" if d_label != d['label'] else ""}
        """)
        st.markdown("Membership functions, with your value marked (hover for values; "
                    "the table above lists the values used):")
        dark = st.session_state.dark_mode
        st.markdown(legend_html(d["category"], dark), unsafe_allow_html=True)
        factors = list(FACTORS)
        for row in (factors[:2], factors[2:]):
            for col, f in zip(st.columns(2), row):
                with col:
                    show_chart(_membership_spec(f, inputs[FACTORS[f]["key"]], d["category"], dark))

        st.markdown("**2. Man's influence on spreading (MIS)**")
        if res["model"] == "III":
            md = res["mis_mliowa"]
            st.markdown(
                f"Weighted MLIOWA with the Most quantifier: order-inducing values u = "
                f"{', '.join(f'{x:g}' for x in md['u'])}, weights "
                f"{', '.join(f'{w:.2f}' for w in md['weights'])} → **{res['main_factors']['MIS']}**"
            )
        elif res["model"] == "II":
            st.markdown(
                f"HA and NMD weighted by MIN with ({MIS_SUB_WEIGHTS['HA']}, {MIS_SUB_WEIGHTS['NMD']}) → "
                f"{', '.join(res['mis_transformed'])}, then LOWA with the Mean quantifier → "
                f"**{res['main_factors']['MIS']}**"
            )
        else:
            st.markdown(f"LOWA of HA and NMD with the Mean quantifier → **{res['main_factors']['MIS']}**")

        st.markdown("**3. Main aggregation**")
        if res["model"] == "III":
            m = res["mliowa"]
            st.dataframe([
                {"Factor": k, "Value": v, "Importance (Table 5)": MAIN_FACTOR_WEIGHTS[k],
                 "sup": m["sup"][i], "u (Table 8)": f"{m['u'][i]:g}", "Weight": f"{m['weights'][i]:.3f}"}
                for i, (k, v) in enumerate(res["main_factors"].items())
            ], hide_index=True, width="stretch")
            st.markdown(f"Weighted mean of label indices = {m['value']:.3f}, rounded → final risk **{risk}** "
                        f"({res['quantifier']} quantifier)")
        elif res["model"] == "II":
            st.dataframe([
                {"Factor": k, "Value": v, "Importance (Table 5)": MAIN_FACTOR_WEIGHTS[k], "MIN(weight, value)": t}
                for (k, v), t in zip(res["main_factors"].items(), res["main_transformed"])
            ], hide_index=True, width="stretch")
            st.markdown(f"Quantifier chosen: **{res['quantifier']}** — {res['case']}")
        else:
            st.markdown(f"Factors: {', '.join(f'{k} = {v}' for k, v in res['main_factors'].items())}")
        if res["model"] != "III":
            weights = ", ".join(f"{w:.2f}" for w in res["quantifier_weights"])
            st.markdown(f"LOWA weights ({res['quantifier']}): [{weights}] → final risk **{risk}**")

        tt = res["two_tuple"]
        st.markdown("**4. 2-tuple value (extension, not in the paper)**")
        st.markdown(
            f"The paper's operators round to a label at every step. Keeping the value as a number and "
            f"rounding once gives β = {tt['beta']:.3f} → **{tt['text']}**. The number in brackets shows "
            f"how far the result sits from the label (−0.5 to +0.5), which separates borderline cases.")

        if mono:
            st.markdown("**5. Monotone correction (extension, not in the paper)**")
            notes = []
            if mono["dispersal_from"]:
                a, b, c = mono["dispersal_from"]
                notes.append(
                    f"Dispersal: traits at or below yours give a higher score. At SF {a:g}, ASR {b:,.0f}, "
                    f"VIA {c:g} (a different dispersal category) the score is {d['score']:.4f}, so the "
                    f"dispersal level is raised from {d_label} to **{d['label']}**.")
            if mono["levels_from"]:
                lf = mono["levels_from"]
                notes.append(
                    f"Model II: with the lower levels DIS {lf['DIS']} and VRS {lf['VRS']} the model "
                    f"chooses the {lf['quantifier']} quantifier and gives a higher risk, so the result is "
                    f"raised from {risk} to **{res['risk']}**.")
            if not notes:
                notes.append("No change: no inputs at or below yours give a higher risk, so the paper's "
                             "result is already monotone here.")
            for n in notes:
                st.markdown(n)


def _comparison_and_sensitivity(inputs, res, q3):
    p_used = res["hamacher_p"]
    st.markdown("## All models on these inputs")
    st.dataframe(compare_models(inputs, p_used, monotone=st.session_state.monotone), hide_index=True, width="stretch")
    st.caption("Model I and Model III with the At least half quantifier always give the same level, so their "
               "agreement is not extra evidence.")

    st.markdown("## Sensitivity analysis")
    stab = stability(inputs, res["model"], p_used, q3, monotone=st.session_state.monotone)
    msg = (f"{stab['unchanged']} of {stab['tested']} small single-input changes leave the risk level "
           f"at **{stab['base']}**.")
    if stab["flips"]:
        st.warning(msg + " The changes below would alter it, so check these inputs carefully.")
        st.dataframe(stab["flips"], hide_index=True, width="stretch")
    else:
        st.success(msg + " The result is stable to small changes in any one input.")
    st.caption("Small change: one label up or down for VRS, SGR, HA and NMD; ×0.75 or ×1.25 for SF, ASR "
               "and VIA; ±1 for LDD; Hamacher p set to 0 or 1.")
    with st.expander("Risk level for every value of each linguistic input (◀ = your input)"):
        st.dataframe(linguistic_sensitivity(inputs, res["model"], p_used, q3, monotone=st.session_state.monotone), width="stretch", hide_index=True)
    with st.expander("Effect of changing each numeric input"):
        st.dataframe(numeric_sensitivity(inputs, res["model"], p_used, q3, monotone=st.session_state.monotone), width="stretch", hide_index=True)
    with st.expander("Effect of the Hamacher parameter p"):
        st.dataframe(hamacher_sensitivity(inputs, res["model"], q3, monotone=st.session_state.monotone), width="stretch", hide_index=True)


def _share_and_download(inputs, res, uncertainty):
    s = st.session_state
    st.markdown("## Share")
    query = encode_assessment()
    url = _share_url(query)
    if url:
        st.code(url, language=None)
        st.caption("Anyone with this link sees the same assessment. "
                   + ("Individual experts' ratings are not in the link, only the combined ratings." if s.experts else ""))
    else:
        st.caption("Copy the address from your browser's address bar to share this assessment.")

    st.markdown("## Download")
    slug = "".join(c if c.isalnum() else "_" for c in (s.species or "assessment"))
    extras = []
    if uncertainty:
        extras.append(("Uncertainty from input ranges", [
            f"{INPUT_NAMES[k]}: {s.ranges[k][0]} to {s.ranges[k][1]}" for k in uncertainty["varied"]] + [
            f"{lab}: {n} of {uncertainty['combinations']} combinations"
            for lab, n in uncertainty["counts"].items() if n]))
    if s.experts:
        extras.append((f"Experts' ratings (combined with LOWA, {s.experts_quantifier})", [
            f"{r.get('Expert', '')}: VRS {r['VRS']}, SGR {r['SGR']}, HA {r['HA']}, NMD {r['NMD']}"
            for r in s.experts]))

    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("Report (PDF)", pdf_report(inputs, res, s.species, extras),
                           file_name=f"{slug}_risk_report.pdf", mime="application/pdf", width="stretch")
    with c2:
        st.download_button("Report (Markdown)", markdown_report(inputs, res, s.species),
                           file_name=f"{slug}_risk_report.md", mime="text/markdown", width="stretch")
    with c3:
        row = {"species": s.species, **inputs, "model": res["model"],
               "dispersal_score": round(res["dispersal"]["score"], 4),
               **res["main_factors"], "risk": res["risk"], "risk_2tuple": res["two_tuple"]["text"]}
        st.download_button("Result (CSV)", rows_to_csv([row]), file_name=f"{slug}_risk_result.csv",
                           mime="text/csv", width="stretch")


# ---------------------------------------------------------------------------
def render():
    s = st.session_state
    page_header("Risk assessment result", eyebrow="Step 3 of 3")
    load_from_link()

    if not s.results:
        st.info("No assessment yet. Enter the species' traits first.")
        if st.button("Enter traits", type="primary"):
            goto("inputs")
        return

    # Keep the address bar in step with the assessment, so it can be shared or bookmarked
    st.query_params.from_dict(encode_assessment())

    res = s.results
    inputs = s.user_inputs
    q3 = s.model3_quantifier
    risk = res["risk"]

    species_txt = f"<strong>Species</strong> <em>{html.escape(s.species)}</em> &middot; " if s.species else ""
    caption = (f"{species_txt}<strong>Model</strong> {MODEL_NAMES[res['model']]} &middot; "
               f"<strong>2-tuple value</strong> {res['two_tuple']['text']} "
               f"(an extension; see step 4 of the calculation)")
    st.markdown(risk_badge_html(risk, caption), unsafe_allow_html=True)

    mono = res.get("monotone")
    if mono and LABEL_INDEX[res["risk"]] > LABEL_INDEX[mono["risk_paper"]]:
        st.info(f"The monotone correction raised this result from **{mono['risk_paper']}** (the paper's "
                f"model) to **{res['risk']}**. Step 5 of the calculation explains why.")
    uncertainty = _uncertainty(inputs, res, q3)
    _experts_table()

    st.markdown("## Factor levels")
    _key_metrics(list(res["main_factors"].values()))

    st.markdown("## Inputs")
    _inputs_summary(inputs)

    st.markdown("## Interpretation and recommended actions")
    _recommendations(LABEL_INDEX[risk])
    _management(inputs, res, q3)
    _second_dispersal(inputs, res)
    _invasion_elsewhere()
    climate_section(s.species)
    _calculation(res, inputs)
    _comparison_and_sensitivity(inputs, res, q3)
    _share_and_download(inputs, res, uncertainty)

    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("New assessment", width="stretch", type="primary"):
            reset_assessment()
            st.query_params.clear()
            goto("models")
    with col2:
        if st.button("Edit inputs", width="stretch"):
            goto("inputs")
    with col3:
        if st.button("Home", width="stretch"):
            goto("home")

