"""Membership-function charts for the dispersal sub-model (Altair)."""

import math

import altair as alt

from .fuzzy_model import CATEGORY_EXPONENTS, ua_sf, ub_asr, uc_via, ud_ldd

# Validated categorical slots 1-2 (light / dark steps) and text inks
_THEME = {
    False: {"s1": "#257de0", "s2": "#f47230", "text": "#191919", "muted": "#666666",
            "grid": "#e5e7eb", "surface": "#ffffff"},
    True: {"s1": "#338ced", "s2": "#e76624", "text": "#efefef", "muted": "#9c9c9c",
           "grid": "#374151", "surface": "#0f172a"},
}

FACTORS = {
    "SF": {"fn": ua_sf, "key": "sf", "title": "Seeds per fruit (Eq. 2)", "max": 1200, "log": False},
    "ASR": {"fn": ub_asr, "key": "asr", "title": "Annual seed rain per m² (Eq. 3)", "max": 1.2e7, "log": True},
    "VIA": {"fn": uc_via, "key": "via", "title": "Seed viability, months (Eq. 4)", "max": 1300, "log": False},
    "LDD": {"fn": ud_ldd, "key": "ldd", "title": "Long-distance dispersal (Eq. 5)", "max": 10, "log": False},
}


def _xs(spec, value):
    hi = max(spec["max"], value * 1.1)
    if spec["log"]:
        lo = 1.0
        return [10 ** (math.log10(lo) + i * (math.log10(hi) - math.log10(lo)) / 240) for i in range(241)]
    return [i * hi / 240 for i in range(241)]


def membership_chart(factor, value, category, dark=False):
    spec = FACTORS[factor]
    th = _THEME[dark]
    power = CATEGORY_EXPONENTS[category].get(factor)
    paper = "Paper's membership function"
    adjusted = f"After category {category} adjustment (power {power:g})" if power else None

    rows = []
    for x in _xs(spec, value):
        u = spec["fn"](x)
        rows.append({"x": x, "membership": u, "curve": paper})
        if adjusted:
            rows.append({"x": x, "membership": u ** power, "curve": adjusted})

    x_value = max(value, 1.0) if spec["log"] else value
    u_now = spec["fn"](value) ** (power or 1)
    domain = [paper] + ([adjusted] if adjusted else [])
    colors = [th["s1"]] + ([th["s2"]] if adjusted else [])
    x_scale = alt.Scale(type="log") if spec["log"] else alt.Scale(domain=[0, max(spec["max"], value * 1.1)])
    # Log axis: ticks and gridlines only at powers of ten, to keep the grid recessive
    x_axis = (alt.Axis(format="~s", values=[10 ** k for k in range(8)]) if spec["log"]
              else alt.Axis(format=",.0f"))

    base = alt.Chart(alt.Data(values=rows))
    lines = base.mark_line(strokeWidth=2).encode(
        x=alt.X("x:Q", title=spec["title"], scale=x_scale, axis=x_axis),
        y=alt.Y("membership:Q", title="Membership", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color(
            "curve:N",
            scale=alt.Scale(domain=domain, range=colors),
            legend=None,  # one shared legend above the small multiples: see legend_html()
        ),
        tooltip=[alt.Tooltip("curve:N", title="Curve"),
                 alt.Tooltip("x:Q", title="Value", format=",.4~g"),
                 alt.Tooltip("membership:Q", title="Membership", format=".3f")],
    )
    marker = alt.Chart(alt.Data(values=[{"x": x_value, "u": u_now, "label": f"Your value: {float(value):,g}"}]))
    rule = marker.mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=th["muted"]).encode(
        x="x:Q", tooltip=[alt.Tooltip("label:N", title="")])
    dot = marker.mark_point(filled=True, size=90, color=colors[-1], stroke=th["surface"],
                            strokeWidth=2, opacity=1).encode(
        x="x:Q", y="u:Q",
        tooltip=[alt.Tooltip("label:N", title=""), alt.Tooltip("u:Q", title="Membership used", format=".3f")])
    text = marker.mark_text(align="left", dx=6, dy=-8, color=th["muted"], fontSize=11).encode(
        x="x:Q", y=alt.value(8), text="label:N")

    return (
        alt.layer(lines, rule, dot, text)
        .properties(height=230, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor=th["muted"], titleColor=th["text"], gridColor=th["grid"],
                        domainColor=th["grid"], tickColor=th["grid"], labelFontSize=11, titleFontSize=12)
    )


def legend_html(category, dark=False):
    """Shared legend for the four charts; text stays in the text colour."""
    th = _THEME[dark]

    def item(color, label):
        return (f'<span style="display:inline-flex;align-items:center;margin-right:18px;color:{th["text"]};'
                f'font-size:0.85rem"><span style="display:inline-block;width:18px;height:3px;'
                f'border-radius:2px;background:{color};margin-right:6px"></span>{label}</span>')

    parts = [item(th["s1"], "Paper's membership function")]
    if CATEGORY_EXPONENTS[category]:
        powers = ", ".join(f"{k}^{v:g}" for k, v in CATEGORY_EXPONENTS[category].items())
        parts.append(item(th["s2"], f"After category {category} adjustment ({powers})"))
    parts.append(item(th["muted"], "Your value (dashed line)"))
    return "<div style='margin:4px 0 8px'>" + "".join(parts) + "</div>"


def sobol_chart(rows, dark=False):
    """Total-effect Sobol index per input, with its 95% bootstrap interval.

    One series, so one colour and no legend; the axis title names the measure.
    """
    th = _THEME[dark]
    data = []
    for r in rows:
        lo, hi = (float(x) for x in r["ST 95% interval"].split(" to ")) if r["ST 95% interval"] else (None, None)
        data.append({"Input": r["Input"], "ST": max(0.0, r["Total effect ST"]),
                     "lo": None if lo is None else max(0.0, lo), "hi": hi, "S1": r["First-order S1"]})
    order = [d["Input"] for d in sorted(data, key=lambda d: -d["ST"])]
    base = alt.Chart(alt.Data(values=data)).encode(
        y=alt.Y("Input:N", sort=order, title=None,
                axis=alt.Axis(labelColor=th["text"], labelLimit=260, ticks=False, domain=False)),
    )
    bars = base.mark_bar(color=th["s1"], cornerRadiusEnd=4, height=14).encode(
        x=alt.X("ST:Q", title="Total-effect Sobol index (share of variance, incl. interactions)",
                scale=alt.Scale(domain=[0, max(1.0, max((d["hi"] or 0) for d in data))]),
                axis=alt.Axis(labelColor=th["muted"], titleColor=th["muted"], gridColor=th["grid"],
                              domain=False, tickCount=5)),
        tooltip=[alt.Tooltip("Input:N"), alt.Tooltip("ST:Q", title="Total effect", format=".2f"),
                 alt.Tooltip("lo:Q", title="95% low", format=".2f"),
                 alt.Tooltip("hi:Q", title="95% high", format=".2f"),
                 alt.Tooltip("S1:Q", title="First-order", format=".2f")],
    )
    ci = base.mark_rule(color=th["text"], strokeWidth=1.5).encode(x="lo:Q", x2="hi:Q")
    return (bars + ci).properties(height=36 * len(data), background="transparent").configure_view(stroke=None)


# One hue, light to dark for more climate variables inside the species' range;
# on the dark surface the order of lightness is reversed.
_SEQ = {
    False: ["#eef4fb", "#d3e3f6", "#aecbef", "#7fade5", "#4f8bd9", "#2a6bc2", "#174b8c"],
    True: ["#1b2636", "#1f3550", "#25476f", "#2d5e93", "#3f7bbd", "#6c9fdc", "#a9c9f1"],
}


def climate_map_chart(cells, dark=False):
    """Sri Lanka's 10' grid cells, shaded by how many of the six climate
    variables fall inside the species' range (6 = full match)."""
    th = _THEME[dark]
    half = 1 / 12
    data = [{"lon0": c["lon"] - half, "lon1": c["lon"] + half, "lat0": c["lat"] - half,
             "lat1": c["lat"] + half, "lat": round(c["lat"], 2), "lon": round(c["lon"], 2),
             "inside": c["inside"]} for c in cells]
    axis = dict(labelColor=th["muted"], titleColor=th["muted"], grid=False, domain=False, tickCount=4)
    return alt.Chart(alt.Data(values=data)).mark_rect(stroke=th["surface"], strokeWidth=0.5).encode(
        x=alt.X("lon0:Q", title="Longitude (°E)", scale=alt.Scale(domain=[79.5, 82.0]), axis=alt.Axis(**axis)),
        x2="lon1:Q",
        y=alt.Y("lat0:Q", title="Latitude (°N)", scale=alt.Scale(domain=[5.8, 9.95]), axis=alt.Axis(**axis)),
        y2="lat1:Q",
        color=alt.Color("inside:O", scale=alt.Scale(domain=list(range(7)), range=_SEQ[dark]),
                        legend=alt.Legend(title="Variables inside the species' range", orient="bottom",
                                          labelColor=th["text"], titleColor=th["muted"], direction="horizontal",
                                          columns=4, titleLimit=320)),
        tooltip=[alt.Tooltip("lat:Q", title="Latitude"), alt.Tooltip("lon:Q", title="Longitude"),
                 alt.Tooltip("inside:Q", title="Variables inside (of 6)")],
    ).properties(width=260, height=420, background="transparent").configure_view(stroke=None)
