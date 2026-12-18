# Invasive Plant Risk Assessment

A web application that estimates how likely an introduced plant species is to become invasive in Sri Lanka. It implements the fuzzy linguistic models of:

> Peiris, H.O.W., Chakraverty, S., Perera, S.S.N. and Ranwala, S.M.W. (2017). *Novel fuzzy linguistic based mathematical model to assess risk of invasive alien plant species.* Applied Soft Computing 59, 326–339. [ResearchGate](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)

You enter four measured dispersal traits and four expert ratings. The app gives a risk level on a seven-level scale, from *Unlikely* to *Extremely High*, and shows every step of the calculation.

Built with Streamlit. Tested on Python 3.11.

---

## Contents

- [Quick start](#quick-start)
- [Using the app](#using-the-app)
- [The model](#the-model)
- [Implementation notes](#implementation-notes)
- [Research findings](#research-findings)
- [Beyond the paper](#beyond-the-paper)
- [Using the models in Python](#using-the-models-in-python)
- [Project structure](#project-structure)
- [Tests](#tests)
- [Network use and privacy](#network-use-and-privacy)
- [Limitations](#limitations)
- [Citation and credits](#citation-and-credits)

---

## Quick start

```bash
git clone https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool.git
cd Fuzzy_Invasive_Species_Risk_Assessment_Tool
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run invasive_risk_dashboard_app.py
```

The app opens at `http://localhost:8501`. To deploy it on Streamlit Community Cloud, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Using the app

An assessment takes three steps: choose a model, enter the traits, and read the result. Every page has its own address, so the browser's Back button works and pages can be bookmarked.

| Page | Address | What it does |
|---|---|---|
| Home | `/home` | Introduction and the risk scale |
| Model selection | `/model-selection` | Choose Model I, II (recommended) or III |
| Input data | `/input-data` | Enter the eight inputs, as single ratings, ranges or several experts' ratings |
| Results | `/results` | Risk level, recommended actions, the full calculation, model comparison, sensitivity, downloads |
| Batch assessment | `/batch-assessment` | Assess a CSV of species, and check the results against known risk levels |
| Weed risk assessment | `/weed-risk-assessment` | The Australian Weed Risk Assessment, as an independent benchmark |
| Model analysis | `/model-analysis` | Consistency check, global sensitivity and calibration of the model |
| Published results | `/published-results` | The results reported in the paper |
| Contact | `/contact` | Builds a pre-filled GitHub issue (there is no mail server) |

Each result has a shareable link, such as `/results?sf=100&asr=10000&via=12&ldd=3&vrs=Medium&sgr=Medium&ha=High&nmd=Medium&model=II`, that reopens it. You can download the result as a PDF report, a Markdown report or a CSV row.

The layout adapts to phones, tablets and laptops, and there is a dark mode.

## The model

### Inputs

| Code | Input | Type |
|---|---|---|
| SF | Seeds per fruit | Number |
| ASR | Annual seed rain per m² | Number |
| VIA | Seed viability, in months | Number |
| LDD | Long-distance dispersal | Score from 0 to 10 |
| VRS | Vegetative reproduction strength | Level |
| SGR | Seed germination requirement (enter the risk it adds: easily met requirements give a higher level) | Level |
| HA | Spread by human activities | Level |
| NMD | Natural and man-made disturbance | Level |

Levels use the paper's seven labels: Unlikely, Very Low, Low, Medium, High, Very High and Extremely High. The input page includes a rating guide that describes each level. It is a draft written for this tool, not part of the paper, and a plant scientist should review it before it is relied on.

### Calculation

1. **Dispersal (DIS).** SF, ASR, VIA and LDD each get a membership value (Eqs. 2–5). The species is placed in one of three dispersal categories, which adjust the memberships. The values are combined with the Hamacher t-norm (Eq. 10), and the result is mapped to a level (Definition 2).
2. **Man's influence (MIS).** HA and NMD are combined: with the experts' weights in Models II and III, with equal weights in Model I.
3. **Risk.** DIS, VRS, SGR and MIS are aggregated by one of three models:
   - **Model I (LOWA):** all four factors weigh equally.
   - **Model II (LWA), recommended:** uses importance weights from three plant-science experts (Table 5): DIS Very High, VRS Very High, SGR Medium, MIS High. The quantifier (Mean, Most or At least half) is chosen from the DIS and VRS levels (Section 6.3). In the paper, it matched Sri Lanka's National Risk Assessment (NRA) most closely.
   - **Model III (weighted MLIOWA):** the same weights, used as order-inducing values (Table 8), with the "At least half" or "Most" quantifier.

### Risk levels

| Level | Meaning |
|---|---|
| Unlikely | Extremely low invasiveness potential |
| Very Low | Very unlikely to become invasive |
| Low | Low probability of invasion |
| Medium | Moderate risk: monitor closely |
| High | High risk: management recommended |
| Very High | Very high risk: urgent action needed |
| Extremely High | Critical risk: immediate intervention required |

## Implementation notes

Where the paper is ambiguous, the tool makes these choices. They are also commented in `invasive_risk/fuzzy_model.py`.

- **Hamacher parameter p (Eq. 10).** The paper does not give its value. The default is 0.5, and it can be changed under Advanced settings on the input page.
- **Dispersal categories (Section 4.2).** Category II is a subset of Category I, so it is tested first. Where Categories I and III overlap (100 ≤ SF ≤ 200 with ASR ≥ 100,000), Category I is used.
- **Model II quantifier cases (Section 6.3).** As printed, every input that meets Case II also meets Case I, so Case II could never apply. Cases II and III are therefore tested before Case I.
- **Model III similarity test (Definition 5).** The definition prints |ind(Iᵢ) − ind(Iⱼ)| < α. Table 8 is only reproduced with ≤, so ≤ is used.
- **The paper's tables.** The paper does not publish each species' VRS, SGR, HA and NMD ratings, so its Tables 3 and 6 cannot be recomputed. The Published results page reproduces the reported results instead: Model II matched the NRA for 25 of the 27 test species and for 8 of the 10 validation species, and was within one level for all of them. The quadratic weighted kappa against the NRA is 0.91 for the test species and 0.84 for the validation species.

## Research findings

The consistency check on the Model analysis page shows that the published model is **not monotone**: a higher trait can give a lower risk.

1. **Dispersal categories.** Each category raises the membership functions to a different power, and the categories switch at fixed thresholds. Crossing a threshold can lower the dispersal level sharply. For example, SF 200 → 201 (with ASR 10, VIA 120, LDD 0) lowers it from High to Unlikely, and VIA 120 → 121 lowers it from Medium to Unlikely. On the scan grid, the dispersal score falls at 936 SF steps, 828 ASR steps and 462 VIA steps. LDD never lowers it.
2. **Model II quantifier switch.** Raising DIS or VRS by one level lowers the risk in 3,168 of 72,030 cases, by up to two levels. Models I and III are monotone.

**Optional monotone correction** (Input data → Advanced settings). The corrected result is the highest risk the model gives for any inputs at or below yours. It only ever raises a result, which is the precautionary choice, and it leaves already-consistent results unchanged. With the correction, the check finds no falls.

## Beyond the paper

These additions are labelled as extensions wherever they appear in the app. None of them changes the paper's result unless you switch it on.

**Uncertainty and several experts**
- **Rating ranges:** give a range, such as VRS *Medium to Very High*, to see the lowest and highest possible risk.
- **Several experts:** each factor is combined with the LOWA operator. The disagreement between experts is shown as an interval type-2 fuzzy range (Karnik–Mendel centroid), beside the full range of every rating any expert gave.
- **2-tuple value:** the result as a level plus an offset from −0.5 to +0.5, such as *High (−0.38)*, to tell borderline results apart.

**Further evidence (on the results page; does not change the risk level)**
- **Invasion history elsewhere:** in how many countries the species is recorded as introduced and as invasive, from the GRIIS country checklists on GBIF.
- **Climate match with Sri Lanka:** the share of Sri Lanka's land whose climate falls inside the range of climates where the species is recorded. It uses GBIF records outside Sri Lanka, six WorldClim 2.1 variables at 10′ resolution, and a BIOCLIM envelope from the 1st to the 99th percentile. Pantropical invaders such as *Lantana camara* match 69–79% of Sri Lanka; temperate species such as *Ulex europaeus* match 0%.
- **What could lower the risk:** the smallest reduction in human activity and disturbance (the factors managers can control) that reaches each lower level.

**Benchmark: Australian Weed Risk Assessment**
- The 49-question system of Pheloung, Williams and Halloy (1999), in its Hawaii-Pacific (HPWRA) form. Scores below 1 mean low risk, 1 to 6 evaluate further, and 7 or more high risk.
- The question wording and points come from published HPWRA assessments. The other scoring rules were reconstructed from 196 published assessments, and reproduce 194 of their totals exactly:
  - the section 3 multiplier set by the climate questions
  - the domestication rule
  - question 2.05 scored through 3.01
  - half points rounded down
- The climate questions can be filled in from the climate match.
- Not included: the HPWRA secondary screen for the "evaluate" band, whose rules could not be confirmed. The minimum number of answers per section follows the figure usually cited from Pheloung et al., which was not checked against the original paper.

**Model analysis**
- **Consistency check:** the monotonicity scan described above, for every model, with and without the correction.
- **Global sensitivity:** Sobol first-order and total-effect indices, with 95% bootstrap intervals.
- **Calibration:** fits the six importance weights to species of known risk, and compares them with the experts' weights on held-out species (k-fold cross-validation, quadratic weighted kappa).
- **Batch validation:** add an `nra` column of known levels to a batch CSV to measure how often each model agrees.

## Using the models in Python

The `invasive_risk` package has no Streamlit dependency apart from the chart module:

```python
from invasive_risk.fuzzy_model import assess

result = assess(sf=100, asr=10000, via=12, ldd=3,
                vrs="Medium", sgr="Medium", ha="High", nmd="Medium", model="II")
print(result["risk"])            # "High"
print(result["two_tuple"]["text"])
```

## Project structure

```
invasive_risk_dashboard_app.py    Entry point: page setup, navigation, sidebar
app_pages/                        One module per page
    common.py                     Shared state, shareable links, result card, chart helper
    home.py, model_selection.py, input_data.py, results.py, batch_assessment.py,
    weed_risk_assessment.py, model_analysis.py, published_results.py, contact.py
    climate_section.py            Climate match section (results and WRA pages)
invasive_risk/                    The models and all calculations
    fuzzy_model.py                Models I, II and III, dispersal sub-model, 2-tuple, experts
    analysis.py                   Comparison, sensitivity, ranges, batch CSV, validation, reports
    research.py                   Consistency check, Sobol indices, calibration, type-2 experts,
                                  management options
    weed_risk_assessment.py       Australian WRA questions and scoring
    climate.py                    Climate match with Sri Lanka
    griis.py                      Invasion history from GRIIS via the GBIF API
    pdf_report.py                 PDF report
    charts.py                     Membership, Sobol and climate-map charts (Altair)
    rating_guide.py               Draft rating guide
    paper_data.py                 Results reported in the paper (Tables 6 and 7)
data/climate_10m.npz              WorldClim 2.1 variables on 10' land cells (5 MB)
tools/build_climate.py            Rebuilds data/climate_10m.npz from the WorldClim files
assets/                           Stylesheets (light theme, dark mode, responsive layout)
tests/                            Unit tests and page smoke tests
.github/workflows/tests.yml       Runs the tests on every push and pull request
```

## Tests

```bash
pip install -r requirements.txt pytest
python -m pytest tests
```

The tests cover:
- the paper's worked examples: Definition 2 with q = 0.62, *Annona glabra* under Model I, *Clidemia hirta* under Models II and III, and Table 8's order-inducing values
- the extensions, the reports and the charts
- the Weed Risk Assessment scoring, checked against one published assessment for each combination of the climate answers
- the climate match, with simulated GBIF responses
- every page, rendered with Streamlit's `AppTest`

GitHub Actions runs them on every push.

## Network use and privacy

The app works offline, except for two optional lookups on the results page, the invasion history and the climate match. Each one runs only when you click its button. It sends the species name, and for the climate match the species' GBIF key, to the public GBIF API at `api.gbif.org`. Nothing else leaves the app, and no account is needed.

## Limitations

- The model was built and validated on Sri Lankan species. Using it elsewhere needs recalibration on locally assessed species; the batch validation and calibration tools are there for that.
- It is a decision-support tool. Combine its results with expert judgement and local ecological knowledge.
- Climate is reported as separate evidence. Making it a factor of the fuzzy model would need importance weights agreed by experts.
- The interface is in English only.

## Citation and credits

If you use this tool, please cite the paper:

```bibtex
@article{peiris2017fuzzy,
  author  = {Peiris, H. O. W. and Chakraverty, S. and Perera, S. S. N. and Ranwala, S. M. W.},
  title   = {Novel fuzzy linguistic based mathematical model to assess risk of invasive alien plant species},
  journal = {Applied Soft Computing},
  volume  = {59},
  pages   = {326--339},
  year    = {2017},
  doi     = {10.1016/j.asoc.2017.06.006}
}
```

Data and methods from other sources:
- **Climate:** WorldClim 2.1 (Fick and Hijmans 2017, *International Journal of Climatology* 37, 4302–4315), licensed CC BY 4.0. `data/climate_10m.npz` is derived from it.
- **Species records and checklists:** GBIF.org and the Global Register of Introduced and Invasive Species (GRIIS).
- **Weed Risk Assessment:** Pheloung, Williams and Halloy (1999), *Journal of Environmental Management* 57, 239–251. Question wording and points are as published by the Hawaii-Pacific Weed Risk Assessment ([plantpono.org](https://plantpono.org)).

This project is part of academic research. For licensing and other use, contact the authors through the [GitHub repository](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool/issues).
