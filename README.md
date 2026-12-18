# Invasive Species Risk Assessment Dashboard

A comprehensive web-based assessment tool for evaluating the invasiveness potential of alien plant species using peer-reviewed fuzzy logic models.

[![GitHub](https://img.shields.io/badge/GitHub-Repository-blue?logo=github)](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool)
[![ResearchGate](https://img.shields.io/badge/ResearchGate-Paper-green)](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)
[![Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io)

## Overview

This dashboard implements scientifically validated fuzzy logic assessment models for evaluating the invasiveness risk of alien plant species. The tool combines:

- **Biological measurements** (quantitative plant traits)
- **Expert knowledge** (qualitative assessments)
- **Fuzzy logic** (to handle uncertainty and imprecision in ecological data)

### Research Foundation

**Publication:** Novel Fuzzy Linguistic based Mathematical model to assess risk of Invasive alien plant species

- **Journal:** Applied Soft Computing (2017)
- **ResearchGate Link:** [View Full Paper](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)

## Features

### Interface
- Plain, flat design with one teal accent colour and Material icons in the navigation
- Result card showing the risk level and its position on the seven-level scale
- Light and dark mode
- Works on desktop, tablet and mobile

### Assessment Models

**Model I — LOWA (Equal Weights)**
- Equal weighting for all main risk factors
- Good for baseline assessments
- Simple and balanced approach

**Model II — LWA (Expert Weights)** Recommended
- Importance weights given by three plant-science experts (paper, Table 5). The weights are linguistic labels, not percentages:
  - Dispersal (DIS): Very High
  - Vegetative Reproduction Strength (VRS): Very High
  - Seed Germination Requirement (SGR): Medium
  - Man's Influence on Spreading (MIS): High (within it: human activities HA High, disturbances NMD Medium)
- The quantifier (Mean, Most or At least half) is chosen automatically from the dispersal and VRS levels (paper, Section 6.3)
- Matched the expert NRA ratings most closely of the paper's three models

**Model III — Weighted MLIOWA**
- The same Table 5 weights, turned into order-inducing values (Table 8) for the weighted majority guided linguistic IOWA operator
- "At least half" quantifier by default (the paper's preferred choice); "Most" is available
- Included for comparison: in the paper it rated two non-invasive species Medium where Model II gave Low

### Analysis tools
- **Step-by-step calculation** for every result: membership values, dispersal category, Hamacher intersection, weights and quantifier
- **Membership charts**: the paper's membership functions for SF, ASR, VIA and LDD (Eqs. 2–5), the category adjustment, and your value marked
- **All-model comparison** on the same inputs
- **Sensitivity analysis**: how many small single-input changes would alter the result, and the risk level for every value of each input
- **Downloads**: a PDF report, a Markdown report and a CSV of each result
- **Shareable links**: every result has its own URL (`/results?sf=…&vrs=…&model=II`), so it can be bookmarked or sent
- **Batch assessment**: upload a CSV of species and get Model I, II and III results for each row
- **Validation**: add an `nra` column of known risk levels to the batch CSV to see how often each model agrees with it, and which Hamacher p fits your data best

### Extensions (not in the paper, labelled as such in the app)
- **Uncertain ratings**: give a range (e.g. VRS *Medium to Very High*) instead of one level. The app shows the lowest and highest possible risk; the headline uses the middle of each range, rounded up (precautionary).
- **Several experts**: enter one row of ratings per expert. Each factor is combined with the LOWA operator (Mean or Most quantifier).
- **2-tuple value**: the result as a label plus a number from −0.5 to +0.5 (Herrera–Martínez 2-tuple), e.g. *High (−0.38)*, to tell borderline results apart.
- **Rating guide**: what each level of VRS, SGR, HA, NMD and LDD means, with examples from the paper's appendix. **This guide is a draft and needs review by a plant scientist** before it is relied on.
- **Expert disagreement (type-2)**: with several experts, each expert's level is a triangular fuzzy set, and at every point an interval type-2 set spans the experts' mean membership ± one standard deviation (with two experts, exactly their union and intersection). Its centroid interval (Karnik–Mendel algorithm), turned back into levels with the paper's Definition 2, gives a risk range that weighs how many experts chose each level. The wider range across every rating any expert gave (the envelope of a hesitant fuzzy linguistic term set) is shown beside it.
- **Invasion history elsewhere**: on request, looks the species up in the Global Register of Introduced and Invasive Species (GRIIS) country checklists through the public GBIF API, and reports in how many countries or regions it is recorded as introduced and as invasive. Shown as separate evidence; it does not change the risk level. Only the species name is sent to api.gbif.org.
- **What could lower the risk**: the smallest reduction in human activity (HA) and disturbance (NMD), the factors managers can control, that reaches each lower risk level.
- **Monotone correction** (optional, Input data → Advanced settings): see *Research findings* below.

### Research tools (Model analysis page, `/analysis`)
- **Consistency check**: raises each input one step at a time and counts how often the risk falls. The dispersal traits are scanned over a grid concentrated at the category boundaries, and all 7⁵ = 16,807 combinations of factor levels are checked, for every model, with and without the correction.
- **Global sensitivity**: Sobol first-order and total-effect indices of the risk level (Saltelli 2010 and Jansen 1999 estimators, 95% bootstrap intervals), over the whole input space or near the current assessment.
- **Calibration**: fits the six importance weights (Table 5) to species with a known risk level by coordinate descent, and compares them with the experts' weights on held-out species (k-fold cross-validation), using exact matches, matches within one level, mean level difference and quadratic weighted kappa.

### Assessment Factors

#### Dispersal Factors (Quantitative)
Measure how effectively seeds spread:
- **SF** — Seeds per fruit
- **ASR** — Annual seed production per m²
- **VIA** — Seed viability (months)
- **LDD** — Long-distance dispersal potential (0-10 scale)

#### Main Risk Factors (Linguistic)
Assess reproductive capability and human influence:
- **VRS** — Vegetative reproduction strength
- **SGR** — Seed germination requirement level (enter the risk it contributes: easily met requirements → higher level)
- **HA** — Human activity influence on spreading
- **NMD** — Natural/man-made disturbance influence

### Risk Level Classification

| Risk Level | Description |
|---|---|
| **Unlikely** | Extremely low invasiveness potential |
| **Very Low** | Very unlikely to become invasive |
| **Low** | Low probability of invasion |
| **Medium** | Moderate invasiveness risk — monitor closely |
| **High** | High invasiveness risk — management recommended |
| **Very High** | Very high invasiveness risk — urgent action needed |
| **Extremely High** | Critical invasiveness risk — immediate intervention required |

## Getting Started

### Prerequisites

- Python 3.9+
- pip or conda package manager
- Modern web browser

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool.git
   cd Fuzzy_Invasive_Species_Risk_Assessment_Tool
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   # Using conda
   conda create -n invasive_species python=3.9
   conda activate invasive_species
   
   # Or using venv
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

```bash
streamlit run invasive_risk_dashboard_app.py
```

The application will open in your default browser at `http://localhost:8501`

## Usage Guide

### Step 1: Home Page
- Review educational information about invasive species
- Understand the assessment process
- Learn about the different models

### Step 2: Model Selection
- Choose Model I (equal importance), Model II (expert weights, recommended) or Model III (weighted MLIOWA)

### Step 3: Input Biological Traits
- **Species name** (optional), used on the results page and in the report
- **Dispersal Factors:** Enter quantitative measurements
  - Seeds per fruit (numeric input)
  - Annual seed production per m² (numeric input)
  - Seed viability in months (numeric input)
  - Long-distance dispersal potential (slider 0-10)

- **Main Risk Factors:** choose how the ratings are given
  - *One rating per factor*: a slider per factor (VRS, SGR, HA, NMD). Drag both ends apart to give a range.
  - *Several experts*: a table with one row per expert, combined with the Mean or Most quantifier
- **Rating guide** (expander): what each level means (draft)
- **Advanced settings** (expander): Hamacher parameter p and the Model III quantifier

### Step 4: View Results
- **Result card** - the risk level and where it sits on the seven-level scale
- **Factor levels** - dispersal, VRS, SGR and man's influence
- **Input Summary** - Review your entered data
- **Management Recommendations** - Guidance based on risk level
- **How this result was calculated** - Every step of the calculation
- **All models on these inputs** - Models I, II and III side by side
- **Sensitivity analysis** - Which small input changes would change the result
- **Download** - PDF report, Markdown report and CSV
- **Share** - a link that reopens this result

### Batch assessment
Use **Batch assessment** to assess many species at once. Download the template CSV, fill one row per species (labels can be full names or `U, VL, L, M, H, VH, EH`), and upload it. Rows with invalid values are listed with the reason.

Add an optional `nra` column with each species' known risk level (for example from a national risk assessment) and the page also shows, for each model: exact matches, matches within one level, mean level difference and bias, the species where the models disagree with your reference, and how the agreement changes with the Hamacher parameter p. This is how the model can be checked or recalibrated for species outside Sri Lanka.

## Navigation

### Main Navigation (Sidebar)
Each page has its own URL, so the browser's Back and Forward buttons work.

| Page | URL |
|---|---|
| **Home** - introduction | `/` |
| **Model selection** | `/models` |
| **Input data** - enter biological traits | `/inputs` |
| **Results** | `/results` |
| **Batch assessment** - assess and validate a CSV of species | `/batch` |
| **Model analysis** - consistency check, global sensitivity, calibration | `/analysis` |
| **Published results** - the paper's results and how often Model II matched the NRA | `/existing` |
| **Contact** - contact and FAQ | `/contact` |

The sidebar also shows the current assessment, the dark mode switch and links to the paper and the source code.

## Styling

Styles are in `assets/styles.css` (light) and `assets/dark.css` (dark-mode overrides), built on CSS variables:

- **Accent:** teal `#0f766e` (dark mode `#2bb3a3`), also set as `primaryColor` in `.streamlit/config.toml`
- **Text:** slate `#0f172a`, `#334155`, `#64748b`
- **Risk levels:** a green-to-red scale, from `#2f855a` (Unlikely) to `#9b2c2c` (Extremely High), used only for the result card's edge and scale marker; text stays in the text colours

## Contact Us & Support

### GitHub Repository
- **Issue Tracker:** Report bugs and request features
- **Discussions:** Ask questions and collaborate
- **Pull Requests:** Contribute improvements

### ResearchGate
- **Paper Access:** View full research publication
- **Author Contact:** Connect with researchers
- **Q&A:** Ask research-related questions

### Contact Form
The Contact page (button) has no mail server. It builds a pre-filled **public GitHub issue** from your message, which you submit on GitHub.

## Important Links

| Link | Purpose |
|---|---|
| [GitHub Repository](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool.git) | Source code, issues, discussions |
| [ResearchGate Paper](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species) | Full research publication |
| `http://localhost:8501` | Dashboard when run locally (`streamlit run invasive_risk_dashboard_app.py`) |

## Citation

If you use this tool in your research, please cite:

```bibtex
@article{fuzzy_invasive_2017,
  title={Novel Fuzzy Linguistic based Mathematical model to assess risk of Invasive alien plant species},
  journal={Applied Soft Computing},
  year={2017}
}
```

## Technical Details

### Backend
- **Language:** Python 3.9+
- **Core Dependencies:**
  - Streamlit 1.50.0 - Web application framework (the app uses `st.navigation`, so older versions will not run it)
  - fpdf2 - PDF reports
- **Models:** Fuzzy logic operators with linguistic aggregation, in `fuzzy_model.py` (no Streamlit dependency)

### Project layout
```
invasive_risk_dashboard_app.py   Entry point: page setup, navigation, sidebar
app_pages/                       One module per page (home, models, inputs, results,
                                 batch, existing, contact) and common.py (shared state,
                                 shareable-link encoding)
fuzzy_model.py                   Models I, II, III, the dispersal sub-model, 2-tuple,
                                 combining experts
analysis.py                      Comparison, sensitivity, ranges, batch CSV, validation,
                                 weighted kappa, Markdown report
research.py                      Consistency check, management options, Sobol indices,
                                 calibration, expert disagreement (envelope and type-2)
external.py                      GRIIS lookup through the GBIF API
report.py                        PDF report
charts.py                        Membership-function and Sobol charts (Altair)
guidance.py                      Rating guide (draft)
paper_data.py                    Results reported in the paper (Tables 6 and 7)
assets/styles.css, dark.css      Styling (light theme and dark-mode overrides)
tests/                           Unit tests and app smoke tests
.github/workflows/tests.yml      Runs the tests on every push and pull request
```

### Frontend
- **Framework:** Streamlit
- **Styling:** custom CSS with CSS variables (see *Styling* above)
- **Charts:** Altair

### Architecture
- **Multi-page application:** 8 pages, each with its own URL
- **Session state:** inputs and results persist while you move between pages
- **Input validation:** out-of-range values and bad CSV rows are reported with the reason

## Data Flow

```
User Input (Biological Traits)
       ↓
Membership Function Calculation
       ↓
Fuzzy Aggregation (Model I, II or III)
       ↓
Linguistic Defuzzification
       ↓
Risk Level Classification
       ↓
Visual Results & Recommendations
```

## Tests

The model is tested against the paper's worked examples (Definition 2 with q = 0.62, Annona glabra under Model I, Clidemia hirta under Models II and III, Table 8's order-inducing values). The analysis helpers, the extensions, the PDF report and the charts are tested too, and `tests/test_app_smoke.py` runs every page with Streamlit's `AppTest`:

```bash
pip install -r requirements.txt pytest
python -m pytest tests
```

GitHub Actions runs the same command on every push and pull request (`.github/workflows/tests.yml`).

## Implementation notes

Where the paper is ambiguous, this tool makes the following choices (also commented in `fuzzy_model.py`):

- **Hamacher parameter p** (Eq. 10): the paper does not state its value. The default is 0.5 and can be changed on the input page.
- **Dispersal categories** (Section 4.2): Category II is tested before Category I because it is a subset of it. Where Categories I and III overlap (100 ≤ SF ≤ 200 with ASR ≥ 100,000), Category I is used.
- **Model II quantifier cases** (Section 6.3): as printed, every input meeting Case II also meets Case I, so Case II could never apply. Cases II and III are therefore tested before Case I.
- **Model III similarity test** (Definition 5): the definition prints |ind(Iᵢ) − ind(Iⱼ)| < α, but Table 8 (sup = 3, 3, 2, 4 with α = 1) is only reproduced with ≤, so ≤ is used. The weights follow the paper's worked example: each value gets Q(uᵢ/n) / Σ Q(uⱼ/n) and the weighted mean of label indices is rounded.
- **Reproducing the paper's tables:** the paper does not publish each species' VRS, SGR, HA and NMD inputs, so Tables 3 and 6 cannot be fully recomputed. The Published results page shows the paper's reported results: Model II matched the NRA for 25 of 27 test species (Table 6) and 8 of 10 validation species (Table 7), and was within one level for all of them.

## Research findings

The consistency check (Model analysis page, and `tests/test_research.py`) shows that the published model is **not monotone**: a higher trait can give a lower risk.

1. **Dispersal categories (Section 4.2).** Each category raises the membership functions to a different power (SF⁶ and VIA^73.5 in Category II, SF^0.5 in Category III), and the categories switch at fixed thresholds. Crossing one changes the power, so the dispersal score can fall sharply:
   - SF 200 → 201 (with ASR 10, VIA 120, LDD 0): dispersal High → Unlikely
   - VIA 120 → 121 months (with SF 1, ASR 10, LDD 0): Medium → Unlikely
   - ASR 20,000 → 20,001 and 99,999 → 100,000 also lower the score

   LDD never lowers it. On the scan grid (p = 0.5) the score falls at 936 SF steps, 828 ASR steps and 462 VIA steps.
2. **Model II quantifier choice (Section 6.3).** Raising the dispersal level or VRS by one level lowers the risk in 3,168 of the 72,030 one-level increases (about 11% of DIS and VRS steps), by up to two levels. Example: with VRS Very High and the other factors Unlikely, raising DIS from Unlikely to Very Low lowers the risk from Medium to Very Low. This also happens with the cases in the order printed in the paper (3,152 falls). With a single quantifier there are none, so the cause is the switch between quantifiers. Models I and III are monotone in all factors.

**Monotone correction.** The corrected result is the highest risk the model gives for any inputs at or below the user's. This is the smallest monotone function that never falls below the published model, so it only ever raises a result, which is the precautionary choice, and it leaves already-consistent results unchanged. Inside each dispersal category box the score rises with every trait, so the maximum is at a box's top corner and at most 12 points need evaluating; for Model II, at most 49 lower DIS and VRS combinations. With the correction, the check finds no falls anywhere, and a randomised test confirms that higher inputs never give a lower risk.

For the paper's own reported results, quadratic weighted kappa between Model II and the NRA is 0.91 (Table 6, test) and 0.84 (Table 7, validation).

### Not done yet

- **Sinhala and Tamil translations**: not added. Scientific text needs a native speaker's review, not machine translation.
- **Recalibration and use outside Sri Lanka**: needs assessed species. The calibration and validation tools are ready; the paper does not publish each species' inputs, so its 37 species cannot be used.
- **Climate and habitat suitability**: needs climate rasters (e.g. WorldClim) and a habitat model per species; adding it as a factor would also need weights that experts have agreed. The GRIIS lookup covers the related question of whether the species has invaded elsewhere.
- **Benchmark against the Australian Weed Risk Assessment**: needs its 49 questions answered for each species.
- **Automatic trait retrieval**: the TRY plant trait database needs an account and a data request.

## Quality Assurance

- ✓ Peer-reviewed models
- ✓ Unit tests against the paper's worked examples
- ✓ Comprehensive error handling
- ✓ Intuitive user interface
- ✓ Professional design
- ✓ Accessible to all users
- ✓ Mobile responsive
- ✓ Dark mode support

## Contributing

We welcome contributions! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is part of academic research. For licensing and usage terms, please contact the authors through the GitHub repository or ResearchGate.

## Acknowledgments

- **Research Foundation:** Applied Soft Computing Journal (2017)
- **Fuzzy Logic Framework:** Expert-weighted aggregation operators
- **User Interface:** Streamlit framework
- **Community:** Open-source contributors and researchers

## FAQ

### How accurate are the assessments?

In the paper, Model II matched the expert ratings of Sri Lanka's National Risk Assessment (NRA) for most of the 27 species used to build it and for most of the 10 species held back for validation. It has not been tested against field data or outside Sri Lanka. It is a decision-support tool and should be combined with expert judgment and local ecological knowledge.

### Can I use this for commercial purposes?

Please contact us through the GitHub repository or ResearchGate for licensing inquiries and commercial use options.

### Where can I find the original research paper?

Access the full paper at:
- [ResearchGate](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)
- [GitHub Repository Documentation](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool)

### How do I report a bug?

Please open an issue on the [GitHub repository](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool/issues) with:
- Clear description of the problem
- Steps to reproduce
- Expected vs. actual behavior
- Screenshots (if applicable)

### Can I contribute to the project?

Yes! We welcome contributions. Please check the GitHub repository for contributing guidelines and open issues.

## Support

For support and inquiries:
- **GitHub Issues:** [Report bugs and request features](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool/issues)
- **GitHub Discussions:** [Ask questions and discuss ideas](https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool/discussions)
- **Contact Form:** The Contact page opens a pre-filled GitHub issue
- **ResearchGate:** [Connect with authors](https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species)

---

**Version:** 1.0  
**Last Updated:** January 2026  
**Status:** Active Development

Made with for ecological research and invasive species management.
