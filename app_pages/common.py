"""State, navigation and helpers shared by the pages."""

import streamlit as st

from invasive_risk.analysis import INPUT_KEYS, LINGUISTIC_KEYS, NUMERIC_KEYS, NUMERIC_LIMITS, central_label, parse_label
from invasive_risk.fuzzy_model import DEFAULT_HAMACHER_P, LABEL_INDEX, LABELS, MODEL_NAMES, assess, combine_experts

# Filled by the main script with the st.Page objects, keyed by short name
PAGES = {}

DEFAULT_INPUTS = {"sf": 100.0, "asr": 10000.0, "via": 12.0, "ldd": 3.0,
                  "vrs": "Medium", "sgr": "Medium", "ha": "Medium", "nmd": "Medium"}


def goto(name):
    st.switch_page(PAGES[name])


def init_state():
    defaults = {
        "user_inputs": {},
        "results": None,
        "model": "II",
        "dark_mode": False,
        "hamacher_p": DEFAULT_HAMACHER_P,
        "model3_quantifier": "At least half",
        "species": "",
        "ranges": {},          # {"vrs": ("Medium", "High"), ...} when unsure
        "experts": None,       # list of {"Expert", "VRS", "SGR", "HA", "NMD"} or None
        "experts_quantifier": "Mean",
        "input_mode": "One rating per factor",
        "monotone": False,     # extension: monotone (precautionary) correction
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_assessment():
    for k in ("user_inputs", "ranges"):
        st.session_state[k] = {}
    st.session_state.results = None
    st.session_state.species = ""
    st.session_state.experts = None


# ---------------------------------------------------------------------------
# Running an assessment
# ---------------------------------------------------------------------------
def run_assessment():
    s = st.session_state
    s.results = assess(*(s.user_inputs[k] for k in INPUT_KEYS), model=s.model, p=s.hamacher_p,
                       model3_quantifier=s.model3_quantifier, monotone=s.monotone)
    return s.results


def combined_expert_labels(experts, quantifier):
    """{factor_key: combined label} from the experts table rows."""
    out = {}
    for key in LINGUISTIC_KEYS:
        out[key] = combine_experts([row.get(key.upper()) for row in experts], quantifier)
    return out


# ---------------------------------------------------------------------------
# Sharing an assessment through the URL (?sf=..&vrs=Medium~High&model=II ...)
# ---------------------------------------------------------------------------
def encode_assessment():
    s = st.session_state
    q = {k: f"{s.user_inputs[k]:g}" for k in NUMERIC_KEYS}
    for k in LINGUISTIC_KEYS:
        lo, hi = s.ranges.get(k, (s.user_inputs[k], s.user_inputs[k]))
        q[k] = lo if lo == hi else f"{lo}~{hi}"
    q["model"] = s.model
    q["p"] = f"{s.hamacher_p:g}"
    if s.model == "III":
        q["q3"] = s.model3_quantifier
    if s.monotone:
        q["mono"] = "1"
    if s.species:
        q["species"] = s.species
    return q


def decode_assessment(params):
    """Inverse of encode_assessment. Raises ValueError with a readable message."""
    if not all(k in params for k in INPUT_KEYS):
        raise ValueError("the link does not contain a complete assessment")
    inputs, ranges = {}, {}
    for k in NUMERIC_KEYS:
        try:
            v = float(params[k])
        except ValueError:
            raise ValueError(f"'{params[k]}' is not a number for {k}") from None
        lo, hi = NUMERIC_LIMITS[k]
        if not lo <= v <= hi:
            raise ValueError(f"{k} = {v:g} is outside {lo:g}–{hi:g}")
        inputs[k] = v
    for k in LINGUISTIC_KEYS:
        parts = [parse_label(x) for x in str(params[k]).split("~")]
        lo, hi = parts[0], parts[-1]
        if LABEL_INDEX[lo] > LABEL_INDEX[hi]:
            lo, hi = hi, lo
        if lo != hi:
            ranges[k] = (lo, hi)
        inputs[k] = central_label(lo, hi)
    model = params.get("model", "II")
    if model not in MODEL_NAMES:
        raise ValueError(f"unknown model '{model}'")
    p = float(params.get("p", DEFAULT_HAMACHER_P))
    if not 0 <= p <= 1:
        raise ValueError("p must be between 0 and 1")
    q3 = params.get("q3", "At least half")
    if q3 not in ("At least half", "Most"):
        raise ValueError(f"unknown Model III quantifier '{q3}'")
    return {"user_inputs": inputs, "ranges": ranges, "model": model, "hamacher_p": p,
            "model3_quantifier": q3, "species": params.get("species", "")[:120],
            "monotone": params.get("mono") == "1"}


# ---------------------------------------------------------------------------
# Presentation
# ---------------------------------------------------------------------------
# Level colours run from green (low) through amber to red (high). They mark the
# card's edge and the active step of the scale; the text stays in text colours.
RISK_COLORS = ["#2f855a", "#4f8a3c", "#7c9a2e", "#c99a1a", "#d9822b", "#c8553d", "#9b2c2c"]
RISK_MEANINGS = [
    "Extremely low invasiveness potential",
    "Very unlikely to become invasive",
    "Low probability of invasion",
    "Moderate risk: monitor closely",
    "High risk: management recommended",
    "Very high risk: urgent action needed",
    "Critical risk: immediate intervention required",
]


def risk_badge_html(risk, caption=""):
    """Result card: the level, its meaning, and where it sits on the 7-level scale."""
    idx = LABEL_INDEX[risk]
    color = RISK_COLORS[idx]
    steps = "".join(
        f'<div class="risk-step{" active" if i == idx else ""}" '
        f'style="{"background:" + color if i == idx else ""}"><span>{lab}</span></div>'
        for i, lab in enumerate(LABELS))
    cap = f'<div class="risk-card-caption">{caption}</div>' if caption else ""
    return (f'<div class="risk-card" style="border-left-color:{color}">'
            f'<div class="risk-card-eyebrow">Overall invasiveness risk</div>'
            f'<div class="risk-card-level">{risk}</div>'
            f'<div class="risk-card-meaning">{RISK_MEANINGS[idx]}</div>'
            f'<div class="risk-scale">{steps}</div>{cap}</div>')


def show_chart(chart, stretch=True):
    """Draw an Altair chart (or its Vega-Lite spec) without re-validating it.

    st.altair_chart validates the Vega-Lite schema on every rerun (about 0.5 s
    per chart); the charts are validated once by the tests, so the app skips it.
    """
    spec = chart if isinstance(chart, dict) else chart.to_dict(validate=False)
    st.vega_lite_chart(spec, use_container_width=stretch)


def page_header(title, lede="", eyebrow=""):
    """Page title block: optional small label above, title, optional one-paragraph intro."""
    eb = f'<div class="eyebrow">{eyebrow}</div>' if eyebrow else ""
    ld = f'<p class="lede">{lede}</p>' if lede else ""
    st.markdown(f'<div class="page-header">{eb}<h1>{title}</h1>{ld}</div>', unsafe_allow_html=True)
