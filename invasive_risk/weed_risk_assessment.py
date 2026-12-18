"""Australian Weed Risk Assessment (Pheloung, Williams & Halloy 1999), in the
form used by the Hawaii-Pacific Weed Risk Assessment (HPWRA, questionnaire
version 20090513).

Extension (not in the paper). A widely used, independent screening system,
shown beside the fuzzy model's result as a benchmark.

Where the rules come from:
- Question wording and the points for each answer: the published HPWRA
  assessments (plantpono.org), which print them beside every question.
- The climate multiplier for section 3, the domestication rule and the
  scoring of 2.05 through 3.01: fitted to the totals of 196 published
  HPWRA assessments; they reproduce 194 totals exactly (the other two look
  like errors in the published PDFs). Half points are rounded down. The
  multiplier table has a single example for each of the combinations (0, 0),
  (1, 0), (1, 1) and (2, 1).
- Outcome bands (score below 1: low risk; 1 to 6: evaluate further; above 6:
  high risk): Plant Pono's description of the HPWRA.
- Minimum answers for a valid assessment (2 on biogeography, 2 on undesirable
  attributes, 6 on biology and ecology): as usually cited from Pheloung et al.
  (1999); not checked against the original paper here.

The HPWRA's secondary screen for species in the "evaluate" band is not
included: its rules could not be confirmed from a public source.
"""

import math

SECTIONS = {
    1: "Domestication and cultivation",
    2: "Climate and distribution",
    3: "Weed elsewhere",
    4: "Undesirable traits",
    5: "Plant type",
    6: "Reproduction",
    7: "Dispersal mechanisms",
    8: "Persistence attributes",
}
# Groups used for the minimum-answers rule
GROUPS = {"Biogeography": (1, 2, 3), "Undesirable attributes": (4, 5), "Biology and ecology": (6, 7, 8)}
MIN_ANSWERS = {"Biogeography": 2, "Undesirable attributes": 2, "Biology and ecology": 6}

# (code, question, points for yes, points for no). Special kinds are scored in score().
QUESTIONS = [
    ("1.01", "Is the species highly domesticated?", -3, 0),
    ("1.02", "Has the species become naturalized where grown?", 1, -1),
    ("1.03", "Does the species have weedy races?", 1, -1),
    ("2.01", "Species suited to tropical or subtropical climate(s)", None, None),
    ("2.02", "Quality of climate match data", None, None),
    ("2.03", "Broad climate suitability (environmental versatility)", 1, 0),
    ("2.04", "Native or naturalized in regions with tropical or subtropical climates", 1, 0),
    ("2.05", "Does the species have a history of repeated introductions outside its natural range?", None, None),
    ("3.01", "Naturalized beyond native range", 1, None),
    ("3.02", "Garden/amenity/disturbance weed", 1, 0),
    ("3.03", "Agricultural/forestry/horticultural weed", 2, 0),
    ("3.04", "Environmental weed", 2, 0),
    ("3.05", "Congeneric weed", 1, 0),
    ("4.01", "Produces spines, thorns or burrs", 1, 0),
    ("4.02", "Allelopathic", 1, 0),
    ("4.03", "Parasitic", 1, 0),
    ("4.04", "Unpalatable to grazing animals", 1, -1),
    ("4.05", "Toxic to animals", 1, 0),
    ("4.06", "Host for recognized pests and pathogens", 1, 0),
    ("4.07", "Causes allergies or is otherwise toxic to humans", 1, 0),
    ("4.08", "Creates a fire hazard in natural ecosystems", 1, 0),
    ("4.09", "Is a shade tolerant plant at some stage of its life cycle", 1, 0),
    ("4.10", "Tolerates a wide range of soil conditions (or limestone conditions if not a volcanic island)", 1, 0),
    ("4.11", "Climbing or smothering growth habit", 1, 0),
    ("4.12", "Forms dense thickets", 1, 0),
    ("5.01", "Aquatic", 5, 0),
    ("5.02", "Grass", 1, 0),
    ("5.03", "Nitrogen fixing woody plant", 1, 0),
    ("5.04", "Geophyte (herbaceous with underground storage organs: bulbs, corms, or tubers)", 1, 0),
    ("6.01", "Evidence of substantial reproductive failure in native habitat", 1, 0),
    ("6.02", "Produces viable seed", 1, -1),
    ("6.03", "Hybridizes naturally", 1, -1),
    ("6.04", "Self-compatible or apomictic", 1, -1),
    ("6.05", "Requires specialist pollinators", -1, 0),
    ("6.06", "Reproduction by vegetative fragmentation", 1, -1),
    ("6.07", "Minimum generative time (years)", None, None),
    ("7.01", "Propagules likely to be dispersed unintentionally (plants growing in heavily trafficked areas)", 1, -1),
    ("7.02", "Propagules dispersed intentionally by people", 1, -1),
    ("7.03", "Propagules likely to disperse as a produce contaminant", 1, -1),
    ("7.04", "Propagules adapted to wind dispersal", 1, -1),
    ("7.05", "Propagules water dispersed", 1, -1),
    ("7.06", "Propagules bird dispersed", 1, -1),
    ("7.07", "Propagules dispersed by other animals (externally)", 1, -1),
    ("7.08", "Propagules survive passage through the gut", 1, -1),
    ("8.01", "Prolific seed production (>1000/m²)", 1, -1),
    ("8.02", "Evidence that a persistent propagule bank is formed (>1 yr)", 1, -1),
    ("8.03", "Well controlled by herbicides", -1, 1),
    ("8.04", "Tolerates, or benefits from, mutilation, cultivation, or fire", 1, -1),
    ("8.05", "Effective natural enemies present locally (e.g. introduced biocontrol agents)", -1, 1),
]

# Answers: "y", "n", "?" (unknown) or None (not answered); 2.01 and 2.02 take
# 0, 1 or 2 (low, intermediate, high); 6.07 takes "1", "2-3" or "4+".
CLIMATE_LEVELS = {0: "Low", 1: "Intermediate", 2: "High"}
GENERATION_POINTS = {"1": 1, "2-3": 0, "4+": -1}
# Section 3 multiplier by (2.01 climate match, 2.02 data quality). With poor
# climate data the worst case is assumed.
MULTIPLIER = {
    (0, 0): 2, (0, 1): 1, (0, 2): 0.5,
    (1, 0): 2, (1, 1): 1.5, (1, 2): 1,
    (2, 0): 2, (2, 1): 2, (2, 2): 2,
}
REPEATED_INTRODUCTIONS = {"y": -2, "?": -1, "n": 0}   # 2.05, scored only when 3.01 is "no"
OUTCOMES = [
    (-99, "Low risk", "Accept: unlikely to become a serious weed."),
    (1, "Evaluate", "Uncertain: more information or a further evaluation is needed."),
    (7, "High risk", "Reject: likely to become a serious weed."),
]


def multiplier(answers):
    climate, quality = answers.get("2.01"), answers.get("2.02")
    if climate is None:
        return 2                  # no climate information: assume the worst, as for poor-quality data
    return MULTIPLIER[(int(climate), int(quality) if quality is not None else 0)]


def question_points(code, answers):
    """Points for one question given all the answers (None when it does not score)."""
    a = answers.get(code)
    if code in ("2.01", "2.02", "2.05"):
        return None               # they act through the multiplier and question 3.01
    if code in ("1.02", "1.03") and answers.get("1.01") != "y":
        return None               # only asked of highly domesticated species
    if code == "6.07":
        return GENERATION_POINTS.get(a)
    if a not in ("y", "n"):
        return None
    _, _, yes, no = next(q for q in QUESTIONS if q[0] == code)
    if code.startswith("3."):
        if a == "y":
            return yes * multiplier(answers)
        if code == "3.01":
            return REPEATED_INTRODUCTIONS.get(answers.get("2.05"), 0)
        return 0
    return yes if a == "y" else no


def outcome(total):
    label, text = OUTCOMES[0][1:]
    for threshold, lab, txt in OUTCOMES:
        if total >= threshold:
            label, text = lab, txt
    return label, text


def answered(code, answers):
    a = answers.get(code)
    return a is not None and a != "?"


def score(answers):
    """Score a WRA. answers: {"1.01": "y", "2.01": 2, "6.07": "1", ...}.

    Returns {"total", "outcome", "advice", "valid", "counts", "sections", "points"}.
    """
    points = {c: question_points(c, answers) for c, *_ in QUESTIONS}
    # Half points (multiplier 0.5 or 1.5) are rounded down, as in the published
    # HPWRA totals (e.g. Buxus sempervirens 7.5 -> 7, Celastrus orbiculatus 13.5 -> 13)
    total = math.floor(sum(p for p in points.values() if p is not None))
    counts = {g: sum(answered(c, answers) for c, *_ in QUESTIONS if int(c[0]) in secs)
              for g, secs in GROUPS.items()}
    valid = all(counts[g] >= MIN_ANSWERS[g] for g in GROUPS)
    sections = {s: sum(p for c, p in points.items() if p is not None and int(c[0]) == s) for s in SECTIONS}
    label, advice = outcome(total)
    return {"total": total, "outcome": label, "advice": advice, "valid": valid, "counts": counts,
            "sections": sections, "points": points, "multiplier": multiplier(answers)}


def suggest_climate(report):
    """Answers to 2.01 and 2.02 suggested by a climate.climate_match() report."""
    return {"2.01": report["wra_201"], "2.02": report["wra_202"]}
