"""Rating guide for the inputs.

DRAFT written for this tool, not taken from the paper. The paper gives no
rubric for its linguistic inputs; these descriptions are anchored on the
species facts in its Appendix B (Tables 11-13) so that different users rate
the same plant the same way. They should be reviewed by a plant-science expert
before being relied on.
"""

GUIDE_STATUS = ("Draft guidance written for this tool, not part of the paper. "
                "Please have it reviewed by a plant-science expert.")

LEVEL_GUIDE = {
    "vrs": {
        "title": "Vegetative reproduction strength (VRS)",
        "intro": "How well the plant reproduces and spreads without seeds.",
        "levels": {
            "Unlikely": "No vegetative reproduction; reproduces only from seed.",
            "Very Low": "Can resprout from its own base after damage, but does not form new plants.",
            "Low": "Occasionally forms new plants vegetatively (a few suckers), spreading slowly.",
            "Medium": "Regularly forms new plants by suckers, layering or rooting branches, "
                      "spreading locally (e.g. Annona glabra, Clusia rosea).",
            "High": "Readily spreads by runners, rhizomes, root buds or rooting stem nodes "
                    "(e.g. Mikania micrantha, Sphagneticola trilobata).",
            "Very High": "Small stem or root fragments root easily and are moved by water or machinery "
                         "(e.g. Alternanthera philoxeroides, Imperata cylindrica rootstock).",
            "Extremely High": "Rapid clonal spread is its main way of invading; any fragment or offshoot "
                              "becomes a new plant (e.g. Eichhornia crassipes, Pistia stratiotes).",
        },
    },
    "sgr": {
        "title": "Seed germination requirement (SGR)",
        "intro": "Enter the RISK this contributes: the easier the seeds' requirements are to meet, "
                 "the HIGHER the level.",
        "levels": {
            "Unlikely": "Seeds rarely or never germinate in the new range.",
            "Very Low": "Needs a very specific, rare trigger (e.g. a particular host, fire or "
                        "long cold period) that is seldom met locally.",
            "Low": "Needs several specific conditions (light gaps, scarification, narrow temperature range).",
            "Medium": "Needs some common conditions, e.g. bare soil or good light.",
            "High": "Germinates under most moist conditions, in sun or partial shade.",
            "Very High": "Germinates readily in a wide range of soils, light and moisture.",
            "Extremely High": "Germinates almost anywhere, quickly, with no dormancy to break.",
        },
    },
    "ha": {
        "title": "Potential to be spread by human activities (HA)",
        "intro": "How much people move the plant, deliberately or by accident.",
        "levels": {
            "Unlikely": "Not used, traded or carried by people.",
            "Very Low": "Rarely moved by people.",
            "Low": "Occasionally moved, e.g. in a few gardens or as a rare contaminant.",
            "Medium": "Sometimes moved in garden waste, soil, on vehicles or clothing.",
            "High": "Often moved: traded as an ornamental or crop, or a frequent contaminant "
                    "of soil, seed lots, vehicles or machinery.",
            "Very High": "Widely planted or traded and regularly moved along roads, waterways and in produce.",
            "Extremely High": "Moved constantly and over long distances through several human pathways.",
        },
    },
    "nmd": {
        "title": "Role of natural and man-made disturbances (NMD)",
        "intro": "How much the plant benefits from disturbance (clearing, roads, floods, fire, grazing).",
        "levels": {
            "Unlikely": "Only establishes in undisturbed habitat; disturbance does not help it.",
            "Very Low": "Disturbance gives it little advantage.",
            "Low": "Slightly favoured by disturbance.",
            "Medium": "Clearly favoured by disturbance, but also needs other conditions.",
            "High": "Quickly colonises cleared land, road sides, field edges or flood banks.",
            "Very High": "Dominates disturbed sites and spreads from them into nearby habitat.",
            "Extremely High": "Colonises almost any disturbance immediately and forms dense stands.",
        },
    },
}

LDD_GUIDE = {
    0: "No long-distance dispersal: seeds fall next to the parent.",
    2: "Short distances only: gravity, explosive pods or ants (e.g. Ulex europaeus).",
    4: "Occasional longer moves: small animals or wind over tens of metres.",
    6: "Regular longer moves: wind-blown seed or fruit eaten by birds and mammals.",
    8: "Frequent long-distance spread: water courses, birds, wind and vehicles "
       "(e.g. Chromolaena odorata, Parthenium hysterophorus).",
    10: "Several efficient long-distance vectors working together, routinely over kilometres.",
}

NUMERIC_GUIDE = {
    "sf": "Average number of seeds in one fruit. Use 1 for single-seeded fruits.",
    "asr": "Seeds falling on one square metre in a year where the plant grows (seed rain). "
           "The paper's species range from about 100 to 1,000,000 (Appendix B).",
    "via": "How long seeds stay alive in the soil seed bank, in months (10 years = 120 months).",
}
