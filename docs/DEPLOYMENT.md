# Deploying on Streamlit Community Cloud

The app runs on Streamlit Community Cloud, which is free. Every push to `main` redeploys it automatically.

## First deployment

1. Push the repository to GitHub. The following must be committed:

   | Path | Contents |
   |---|---|
   | `invasive_risk_dashboard_app.py` | Entry point |
   | `app_pages/`, `invasive_risk/` | Pages and models |
   | `assets/` | Stylesheets |
   | `data/climate_10m.npz` | Climate grid for the climate match (5 MB) |
   | `requirements.txt` | Dependencies |
   | `.streamlit/config.toml` | Theme and settings |

2. At [share.streamlit.io](https://share.streamlit.io), choose **Create app**, then:
   - pick the repository `Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool` and the branch `main`
   - set the main file path to `invasive_risk_dashboard_app.py`
   - choose Python 3.11 under **Advanced settings**, to match the tests
3. Click **Deploy**. The first build takes a few minutes.
4. In the app's settings, add a short description, so the app is easier to find in search results.

## Requirements

`requirements.txt` pins `streamlit==1.50.0`. The app uses `st.navigation`, so older versions will not run it. The other requirements are:
- `fpdf2`, for the PDF report
- `numpy` and `Pillow`, for the climate match

## Settings (`.streamlit/config.toml`)

- **Theme:** teal accent `#0f766e` on a light background. Users can switch to dark mode in the sidebar.
- **`showErrorDetails = "none"`:** visitors see a generic error message, and the full traceback goes to the log (*Manage app* → logs). Set it to `"full"` when debugging locally.
- **`toolbarMode = "minimal"`:** hides the developer menu from visitors.

## Behaviour on the server

- **Page addresses:** `/home`, `/model-selection`, `/input-data`, `/results`, `/batch-assessment`, `/weed-risk-assessment`, `/method`, `/model-analysis`, `/published-results` and `/contact`. A shared result link reopens the result, for example `https://<your-app>.streamlit.app/results?sf=100&asr=10000&...`.
- **Network:** the optional invasion-history and climate lookups call `https://api.gbif.org`, which Streamlit Cloud allows. Without internet access, the rest of the app still works, and the lookups report that GBIF could not be reached.
- **Caching:**
  - Lookups are cached for a day.
  - The Model analysis consistency scan takes about 15 seconds the first time. Its result is cached on disk, so later visits are instant until the app is redeployed.

## Updating

```bash
python -m pytest tests          # check before pushing
git push origin main            # Streamlit Cloud redeploys automatically
```

## Troubleshooting

| Problem | Check |
|---|---|
| Build fails | `requirements.txt` is in the repository root, and the build log names the missing package |
| `ModuleNotFoundError: invasive_risk` | The `invasive_risk/` folder, including `__init__.py`, is committed |
| Climate match says the data file is missing | `data/climate_10m.npz` is committed (it is not covered by `.gitignore`) |
| A new page appears after a push, but changes to existing pages do not | Streamlit kept the old page modules in memory. Choose *Manage app* → ⋮ → **Reboot app** |
| Error page with no details | Read the log under *Manage app*, or set `showErrorDetails = "full"` locally |
