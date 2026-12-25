"""Method page: every equation the tool uses, with the paper's numbering, and a
worked example computed live from the current (or a default) assessment."""

import streamlit as st

from app_pages.common import DEFAULT_INPUTS, goto, page_header
from invasive_risk.analysis import INPUT_KEYS
from invasive_risk.companion_dispersal import EXPONENTS as COMPANION_EXPONENTS
from invasive_risk.companion_dispersal import WEIGHTS as COMPANION_WEIGHTS
from invasive_risk.companion_dispersal import companion_dispersal
from invasive_risk.fuzzy_model import (
    CATEGORY_EXPONENTS,
    LABEL_INDEX,
    LABELS,
    LINGUISTIC_TFS,
    MAIN_FACTOR_WEIGHTS,
    MIS_SUB_WEIGHTS,
    QUANTIFIERS,
    assess,
    characteristic_values,
    label_distances,
    quantifier_weights,
)

_SHORT = dict(zip(LABELS, ("U", "VL", "L", "M", "H", "VH", "EH")))


def _s(label):
    """s_i notation for a label, e.g. s_4 (H)."""
    return rf"s_{{{LABEL_INDEX[label]}}}\,(\text{{{_SHORT[label]}}})"


def _section(title, intro=""):
    st.markdown(f"## {title}")
    if intro:
        st.markdown(intro)


# ---------------------------------------------------------------------------
# The equations
# ---------------------------------------------------------------------------
def _overview():
    _section("Overview", "The risk is found in three stages. Each stage is set out below with the paper's "
                         "equation numbers, followed by a worked example on this page's inputs.")
    cols = st.columns(3)
    steps = [
        ("1. Dispersal sub-model", "Four measured traits (SF, ASR, VIA, LDD) become fuzzy memberships, are "
         "combined with the Hamacher t-norm and give the dispersal level DIS (Section 4)."),
        ("2. Man's influence", "The ratings HA and NMD are combined into one level, MIS, with the same "
         "operator as the main step of each model (Sections 5.2, 6.3 and 7)."),
        ("3. Main aggregation", "DIS, VRS, SGR and MIS are combined into the risk level by LOWA (Model I), "
         "LWA (Model II) or weighted MLIOWA (Model III)."),
    ]
    for col, (title, text) in zip(cols, steps):
        col.markdown(f'<div class="step-card"><div class="step-title">{title}</div>'
                     f'<div class="step-text">{text}</div></div>', unsafe_allow_html=True)


def _term_set():
    _section("Linguistic term set (Section 3)",
             "Ratings and results use seven labels. Each is a triangular fuzzy number between 0 and 1, "
             "written (a, l, r) for its peak and its left and right widths.")
    st.latex(r"S=\{s_0=\text{U},\ s_1=\text{VL},\ s_2=\text{L},\ s_3=\text{M},\ s_4=\text{H},\ "
             r"s_5=\text{VH},\ s_6=\text{EH}\},\qquad \operatorname{Neg}(s_i)=s_{T-i},\ T=6")
    rows = [{"Label": f"s{LABEL_INDEX[lab]}  {lab}", "Peak a": a, "Support": f"[{a - l:.2f}, {a + r:.2f}]",
             "G1 (Eq. 15)": round(characteristic_values(lab)[0], 4),
             "G2 (Eq. 17)": round(characteristic_values(lab)[1], 4),
             "G3 (Eq. 18)": round(characteristic_values(lab)[2], 4)}
            for lab, (a, l, r) in LINGUISTIC_TFS.items()]
    st.dataframe(rows, hide_index=True, width="stretch")


def _dispersal():
    _section("Stage 1: dispersal sub-model (Section 4)",
             "Each trait has a Z-shaped membership function. A high membership means the trait adds "
             "little to the risk.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Seeds per fruit, SF (Eq. 2)**")
        st.latex(r"U_A(x)=\begin{cases}1 & x<1\\ 1-2\left(\frac{x-1}{1000}\right)^2 & 1\le x\le 501\\"
                 r" 2\left(\frac{x-1001}{1000}\right)^2 & 501<x\le 1001\\ 0 & x>1001\end{cases}")
        st.markdown("**Seed viability in months, VIA (Eq. 4)**")
        st.latex(r"U_C(x)=\begin{cases}1 & x<3\\ 1-\frac{2(x-3)^2}{2\,376\,060} & 3\le x<602\\"
                 r" \frac{2(1200-x)^2}{1\,028\,572} & 602\le x\le 1200\\ 0 & x>1200\end{cases}")
    with c2:
        st.markdown("**Annual seed rain per m², ASR (Eq. 3)**")
        st.latex(r"U_B(x)=\begin{cases}\frac{2(10\,000-x)^2}{8\times10^{8}}+0.75 & 0\le x<10\,000\\"
                 r" \frac{2(100\,000-x)^2}{5.4\times10^{10}}+0.45 & 10\,000\le x<100\,000\\"
                 r" \frac{2(10^{7}-x)^2}{4.356\times10^{14}} & 100\,000\le x\le 10^{7}\\"
                 r" 0 & x>10^{7}\end{cases}")
        st.markdown("**Long-distance dispersal, LDD, 0 to 10 (Eq. 5)**")
        st.latex(r"U_D(x)=\begin{cases}1-\frac{2x^2}{160} & 0\le x<2\\ 0.95-\frac{2(x-2)^2}{60} & 2\le x<5\\"
                 r" \frac{2(10-x)^2}{77} & 5\le x\le 10\end{cases}")

    st.markdown("**Categories: concentration and dilation (Eqs. 11 and 12).** A membership is raised to a "
                "power that depends on the plant's category: a power above 1 concentrates it, below 1 dilates it.")
    rule = {"II": "ASR ≤ 20,000, VIA ≤ 120 months and SF ≤ 200 (tested first)",
            "I": "SF ≤ 200", "III": "ASR ≥ 100,000 and SF ≥ 100", "IV": "any other plant"}
    st.dataframe([{"Category": c, "Condition": rule[c],
                   "Change to the memberships": "; ".join(f"{k} membership raised to the power {v:g}" for k, v in
                                                          CATEGORY_EXPONENTS[c].items()) or "none"}
                  for c in ("II", "I", "III", "IV")], hide_index=True, width="stretch")

    st.markdown("**Hamacher t-norm (Eq. 10)**, applied in turn to the four memberships; the dispersal score "
                "is its complement.")
    st.latex(r"H_p(a,b)=\frac{ab}{p+(1-p)\,(a+b-ab)},\qquad 0\le p\le 1")
    st.latex(r"q=1-H_p\Big(H_p\big(H_p(U_A,U_B),\,U_C\big),\,U_D\Big)\in[0,1]")
    st.caption("The paper does not give p. The tool uses 0.5, which can be changed on the Input data page.")

    st.markdown("**From a number to a label (Definition 2, Eq. 13).** The score q gets the label whose "
                "characteristic values are nearest, with c = 3:")
    st.latex(r"h(q,l_t)=\begin{cases}c & q\notin\operatorname{Supp}(l_t)\\ \sum_{j=1}^{3}\big(q-G_j(l_t)\big)^2 "
             r"& q\in\operatorname{Supp}(l_t)\end{cases},\qquad \text{DIS}=\arg\min_{l_t\in S} h(q,l_t)")
    st.latex(r"G_1=\frac{x_1+x_2+x_3}{3},\qquad G_2=x_2+\frac{(x_3-x_2)-(x_2-x_1)}{6},\qquad G_3=x_2")
    st.caption("x1, x2 and x3 are the left end, peak and right end of the label's triangle. Eq. 15, as "
               "printed, simplifies to the mean of the three points.")


def _quantifiers():
    _section("Quantifiers and weights (Eqs. 19 and 20)",
             "A fuzzy linguistic quantifier Q turns into OWA weights for n values (Yager's method):")
    st.latex(r"Q(r)=\begin{cases}0 & r<a\\ \frac{r-a}{b-a} & a\le r\le b\\ 1 & r>b\end{cases},\qquad "
             r"w_i=Q\!\left(\tfrac{i}{n}\right)-Q\!\left(\tfrac{i-1}{n}\right),\qquad "
             r"\text{Mean: } w_i=\tfrac{1}{n}")
    rows = []
    for name, params in QUANTIFIERS.items():
        rows.append({"Quantifier": name, "(a, b)": "pure average" if params is None else str(params),
                     "Weights, n = 4": ", ".join(f"{w:g}" for w in quantifier_weights(4, name)),
                     "Weights, n = 2": ", ".join(f"{w:g}" for w in quantifier_weights(2, name))})
    st.dataframe(rows, hide_index=True, width="stretch")


def _models():
    _section("Stage 3: the three models")
    st.markdown("### Model I: LOWA, all factors equally important (Section 5, Definition 3)")
    st.markdown("The labels are sorted in descending order, b₁ ≥ b₂ ≥ … ≥ bₘ, and combined from the "
                "bottom up by the convex combination of two labels:")
    st.latex(r"\phi(a_1,\dots,a_m)=w_1\odot b_1\oplus(1-w_1)\odot C^{m-1}\{\beta_h,b_h\},\qquad "
             r"\beta_h=\frac{w_h}{\sum_{k=2}^{m}w_k}")
    st.latex(r"C^{2}\{w_1,s_j;\,1-w_1,s_i\}=s_k,\qquad k=\min\{T,\ i+\operatorname{round}(w_1(j-i))\},\quad j\ge i")
    st.latex(r"\text{MIS}=\phi_{\text{Mean}}(\text{HA},\text{NMD}),\qquad "
             r"\text{Risk}=\phi_{Q}(\text{DIS},\text{VRS},\text{SGR},\text{MIS})")
    st.caption("With the Mean quantifier the tool takes the plain average of the label indices, rounded once "
               "(halves up). This reading reproduces the paper's Model I results for all 37 species; "
               "rounding at each step reproduces only 24.")

    st.markdown("### Model II: LWA with the experts' importance weights (Section 6, Definition 4)")
    w = MAIN_FACTOR_WEIGHTS
    st.markdown("Each value is first limited by its importance weight with the classical MIN, then the "
                "results are combined by LOWA. The weights are from three plant-science experts (Table 5): "
                + ", ".join(f"{k} **{v}**" for k, v in {**w, **MIS_SUB_WEIGHTS}.items()) + ".")
    st.latex(r"g(I,a)=\min(I,a),\qquad \text{MIS}=\phi_{\text{Mean}}\big(g(I_{HA},\text{HA}),\,"
             r"g(I_{NMD},\text{NMD})\big)")
    st.latex(r"\text{Risk}=\phi_{Q}\big(g(I_{DIS},\text{DIS}),\,g(I_{VRS},\text{VRS}),\,g(I_{SGR},\text{SGR}),\,"
             r"g(I_{MIS},\text{MIS})\big)")
    st.markdown("The quantifier Q depends on the weighted levels (Section 6.3). The cases are tested in this order:")
    st.dataframe([
        {"Order": "1", "Paper's case": "II", "Condition": "g(DIS) = High, g(VRS) Medium or Low, g(SGR) = Medium",
         "Quantifier": "At least half"},
        {"Order": "2", "Paper's case": "III", "Condition": "g(DIS) ≤ Low and g(VRS) ≤ Low", "Quantifier": "Most"},
        {"Order": "3", "Paper's case": "I", "Condition": "g(DIS) ≥ Neg(g(VRS))", "Quantifier": "Mean"},
        {"Order": "4", "Paper's case": "I, otherwise", "Condition": "g(DIS) < Neg(g(VRS))",
         "Quantifier": "At least half"},
    ], hide_index=True, width="stretch")
    st.caption("As printed, every input that meets Case II also meets Case I, so Case II could never apply. "
               "The more specific cases are therefore tested first.")

    st.markdown("### Model III: weighted MLIOWA (Section 7, Definition 5)")
    st.markdown("The importance weights decide the order and the weight of each value, so that factors "
                "whose importance many others share count most. With α = 1:")
    st.latex(r"\mathrm{sup}_i=\sum_{j=1}^{n}\big[\,|\operatorname{ind}(I_i)-\operatorname{ind}(I_j)|\le\alpha\,\big],"
             r"\qquad u_i=\frac{\mathrm{sup}_i+\operatorname{ind}(I_i)}{2}")
    st.latex(r"w_i=\frac{Q(u_i/n)}{\sum_{j=1}^{n}Q(u_j/n)},\qquad "
             r"\text{Risk}=s_k,\ k=\operatorname{round}\Big(\sum_i w_i\operatorname{ind}(p_i)\Big)")
    st.caption("Definition 5 prints “< α”, but the paper's Table 8 (sup = 3, 3, 2, 4) is reproduced only "
               "with “≤ α”. MIS is found the same way from HA and NMD with the Most quantifier.")


def _extensions():
    _section("Extensions (not in the paper)",
             "These are labelled as extensions wherever they appear, and none changes the paper's result "
             "unless it is switched on.")
    st.markdown("**Graded result: the 2-tuple value (Herrera and Martínez, 2000).** The same calculation, "
                "but the value stays a number until the end. β is the unrounded index on 0 to 6:")
    st.latex(r"\Delta(\beta)=(s_i,\alpha),\qquad i=\operatorname{round}(\beta),\quad \alpha=\beta-i\in[-0.5,0.5)")
    st.markdown("**Second opinion on dispersal** (Peiris et al. 2017b, *Annals of Fuzzy Mathematics and "
                "Informatics* 13(3)). A weighted sum of the complements of the same memberships, with "
                "fuzzy AHP weights:")
    st.latex(r"D=100\sum_{k\in\{SF,ASR,VIA,LDD\}}w_k\,\big(1-U_k\big)^{e_k}")
    st.dataframe([{"": "Weights, Chang", **dict(zip(("SF", "ASR", "VIA", "LDD"), COMPANION_WEIGHTS["Chang"]))},
                  {"": "Weights, Buckley", **dict(zip(("SF", "ASR", "VIA", "LDD"), COMPANION_WEIGHTS["Buckley"]))},
                  {"": "Exponents, ASR ≤ 20,000 and VIA ≤ 36",
                   **{k: round(v, 4) for k, v in zip(("SF", "ASR", "VIA", "LDD"), COMPANION_EXPONENTS["I"])}},
                  {"": "Exponents, otherwise",
                   **{k: round(v, 4) for k, v in zip(("SF", "ASR", "VIA", "LDD"), COMPANION_EXPONENTS["II"])}}],
                 hide_index=True, width="stretch")
    st.markdown("**Monotone correction.** The paper's model can give a lower risk when a trait rises. The "
                "correction takes the highest risk over all inputs at or below those entered, which is the "
                "smallest change that removes this:")
    st.latex(r"\tilde R(x)=\max_{y\le x}R(y)")


# ---------------------------------------------------------------------------
# Worked example
# ---------------------------------------------------------------------------
def _fmt(x, d=4):
    return f"{x:.{d}f}"


def _worked_example():
    s = st.session_state
    inputs = s.user_inputs if s.get("user_inputs") and all(k in s.user_inputs for k in INPUT_KEYS) \
        else DEFAULT_INPUTS
    own = inputs is not DEFAULT_INPUTS
    p = float(s.get("hamacher_p", 0.5))
    _section("Worked example",
             ("Computed from **your current inputs**" if own else
              "Computed from the **example inputs** (enter your own on the Input data page)")
             + f", with p = {p:g}. Each figure below is calculated live.")
    st.dataframe([{k.upper(): (f"{v:g}" if isinstance(v, float) else v) for k, v in inputs.items()}],
                 hide_index=True, width="stretch")

    runs = {m: assess(*(inputs[k] for k in INPUT_KEYS), model=m, p=p) for m in ("I", "II", "III")}
    d = runs["II"]["dispersal"]
    raw, adj = d["raw"], d["adjusted"]

    st.markdown("### Stage 1: dispersal")
    st.latex(rf"U_A={_fmt(raw['SF'])},\quad U_B={_fmt(raw['ASR'])},\quad U_C={_fmt(raw['VIA'])},\quad "
             rf"U_D={_fmt(raw['LDD'])}")
    changed = CATEGORY_EXPONENTS[d["category"]]
    st.markdown(f"Category **{d['category']}**" + (
        ": " + ", ".join(f"{k} membership raised to the power {v:g} → {_fmt(adj[k])}" for k, v in changed.items())
        if changed else ": no change to the memberships."))
    st.latex(rf"q=1-H_{{{p:g}}}(\dots)=1-{_fmt(d['intersection'])}={_fmt(d['score'])}")
    dist = label_distances(d["score"])
    st.markdown("Distance h(q, l) from q to each label (3 where q is outside the label's support):")
    st.dataframe([{lab: round(dist[lab], 4) for lab in LABELS}], hide_index=True, width="stretch")
    st.markdown(f"The smallest distance h(q, l) is for **{d['label']}**, so DIS = **{d['label']}**.")

    st.markdown("### Stages 2 and 3: each model")
    cols = st.columns(3)
    vrs, sgr, ha, nmd = (inputs[k] for k in ("vrs", "sgr", "ha", "nmd"))
    dis = d["label"]
    with cols[0]:
        r = runs["I"]
        mis = r["main_factors"]["MIS"]
        st.markdown("**Model I (LOWA, Mean)**")
        st.latex(rf"\text{{MIS}}=\operatorname{{round}}\Big(\tfrac{{{LABEL_INDEX[ha]}+{LABEL_INDEX[nmd]}}}{{2}}\Big)"
                 rf"={_s(mis)}")
        idx = [LABEL_INDEX[x] for x in (dis, vrs, sgr, mis)]
        st.latex(rf"\operatorname{{round}}\Big(\tfrac{{{'+'.join(map(str, idx))}}}{{4}}\Big)"
                 rf"=\operatorname{{round}}({sum(idx) / 4:g})={_s(r['risk'])}")
    with cols[1]:
        r = runs["II"]
        st.markdown("**Model II (LWA)**")
        g = r["main_transformed"]
        st.latex(r"g=(" + r",\ ".join(rf"\text{{{_SHORT[x]}}}" for x in g) + r")")
        st.markdown(f"MIS = **{r['main_factors']['MIS']}**. {r['case']}, so the quantifier is "
                    f"**{r['quantifier']}** with weights "
                    f"({', '.join(f'{w:g}' for w in r['quantifier_weights'])}).")
        st.latex(rf"\text{{Risk}}={_s(r['risk'])}")
    with cols[2]:
        r = runs["III"]
        m = r["mliowa"]
        st.markdown("**Model III (MLIOWA, At least half)**")
        st.latex(r"u=(" + ",\\ ".join(f"{x:g}" for x in m["u"]) + r")")
        st.latex(r"w=(" + ",\\ ".join(f"{x:.3f}" for x in m["weights"]) + r")")
        st.latex(rf"\textstyle\sum_i w_i\,\operatorname{{ind}}(p_i)={m['value']:.3f}\ \Rightarrow\ {_s(r['risk'])}")

    comp = companion_dispersal(*(inputs[k] for k in ("sf", "asr", "via", "ldd")))
    st.markdown(f"**Extensions.** Graded results: Model I {runs['I']['two_tuple']['text']}, Model II "
                f"{runs['II']['two_tuple']['text']}, Model III {runs['III']['two_tuple']['text']}. Second "
                f"opinion on dispersal: {comp['scores']['Chang']:.1f} of 100 ({comp['levels']['Chang']}).")
    checks = _independent_checks(inputs, p, runs)
    if all(ok for _, ok in checks):
        st.success("Check passed: recomputing each stage directly from the equations above gives the same "
                   "results as the Results page (" + "; ".join(name for name, _ in checks) + ").")
    else:
        st.error("Check failed for: " + "; ".join(name for name, ok in checks if not ok))


def _round_half_up(x):
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def _lowa_from_equations(idxs, quantifier):
    """Definition 3 written out: sort, weights from Eq. 19, convex combination from the bottom up."""
    idxs = sorted(idxs, reverse=True)
    n = len(idxs)
    if quantifier == "Mean":
        return _round_half_up(sum(idxs) / n)
    a, b = {"Most": (0.3, 0.8), "At least half": (0.0, 0.5)}[quantifier]

    def q(r):
        return 0.0 if r < a else 1.0 if r > b else (r - a) / (b - a)

    w = [q(i / n) - q((i - 1) / n) for i in range(1, n + 1)]

    def comb(vals, wts):
        if len(vals) == 1:
            return vals[0]
        rest = sum(wts[1:])
        if rest <= 1e-12:
            return vals[0]
        i = comb(vals[1:], [x / rest for x in wts[1:]])
        return min(6, i + _round_half_up(wts[0] * (vals[0] - i)))

    return comb(idxs, w)


def _model2_from_equations(dis, vrs, sgr, ha, nmd):
    """Section 6.3 written out with the Table 5 weights (VH, VH, M, H; HA H, NMD M)."""
    VH, H, M, L = 5, 4, 3, 2
    mis = _lowa_from_equations([min(H, ha), min(M, nmd)], "Mean")
    g = [min(VH, dis), min(VH, vrs), min(M, sgr), min(H, mis)]
    if g[0] == H and g[1] in (M, L) and g[2] == M:
        quant = "At least half"
    elif g[0] <= L and g[1] <= L:
        quant = "Most"
    elif g[0] >= 6 - g[1]:
        quant = "Mean"
    else:
        quant = "At least half"
    return _lowa_from_equations(g, quant)


def _independent_checks(inputs, p, runs):
    """Recompute each stage from the printed equations, without the model's own helpers."""
    sf, asr, via, ldd = (float(inputs[k]) for k in ("sf", "asr", "via", "ldd"))
    ua = 1.0 if sf < 1 else 1 - 2 * ((sf - 1) / 1000) ** 2 if sf <= 501 else \
        2 * ((sf - 1001) / 1000) ** 2 if sf <= 1001 else 0.0
    ub = 2 * (10000 - asr) ** 2 / 8e8 + 0.75 if asr < 10000 else \
        2 * (100000 - asr) ** 2 / 5.4e10 + 0.45 if asr < 100000 else \
        2 * (1e7 - asr) ** 2 / 4.356e14 if asr <= 1e7 else 0.0
    uc = 1.0 if via < 3 else 1 - 2 * (via - 3) ** 2 / 2376060 if via < 602 else \
        2 * (1200 - via) ** 2 / 1028572 if via <= 1200 else 0.0
    ud = 1 - 2 * ldd ** 2 / 160 if ldd < 2 else 0.95 - 2 * (ldd - 2) ** 2 / 60 if ldd < 5 else \
        2 * (10 - ldd) ** 2 / 77
    if asr <= 20000 and via <= 120 and sf <= 200:
        ua, uc = ua ** 6, uc ** 73.5
    elif sf <= 200:
        ua = ua ** 6
    elif asr >= 100000 and sf >= 100:
        ua = ua ** 0.5

    def ham(a, b):
        den = p + (1 - p) * (a + b - a * b)
        return a * b / den if den > 0 else 0.0

    q = 1 - ham(ham(ham(ua, ub), uc), ud)
    d = runs["II"]["dispersal"]
    ind = LABEL_INDEX
    vrs, sgr, ha, nmd = (ind[inputs[k]] for k in ("vrs", "sgr", "ha", "nmd"))
    dis = ind[d["label"]]
    mis1 = _round_half_up((ha + nmd) / 2)
    risk1 = _round_half_up((dis + vrs + sgr + mis1) / 4)
    r3 = runs["III"]["mliowa"]
    risk2 = _model2_from_equations(dis, vrs, sgr, ha, nmd)
    return [
        ("dispersal score", abs(q - d["score"]) < 1e-9),
        ("Model I", LABELS[risk1] == runs["I"]["risk"]),
        ("Model II", LABELS[risk2] == runs["II"]["risk"]),
        ("Model III", LABELS[min(6, _round_half_up(sum(w * ind[x] for w, x in zip(
            r3["weights"], (d["label"], inputs["vrs"], inputs["sgr"], runs["III"]["main_factors"]["MIS"])))))]
         == runs["III"]["risk"]),
    ]

def render():
    page_header("Method and equations",
                "Every equation the tool uses, numbered as in Peiris et al. (2017), with the choices made "
                "where the paper is unclear and a worked example on your own inputs.",
                eyebrow="Reference")
    _overview()
    _term_set()
    _dispersal()
    _quantifiers()
    _models()
    _extensions()
    _worked_example()

    st.divider()
    col1, _, col3 = st.columns([1, 2, 1.4])
    with col1:
        if st.button("Back to home", width="stretch"):
            goto("home")
    with col3:
        if st.button("Start an assessment", width="stretch", type="primary"):
            goto("models")
