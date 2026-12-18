# Streamlit Cloud Deployment Guide

This guide will help you deploy the Invasive Species Risk Assessment Dashboard to Streamlit Cloud for free hosting and sharing.

## Prerequisites

Before you start, make sure you have:

1. A GitHub account
2. A Streamlit Cloud account
3. Git installed on your computer

## Step-by-Step Deployment

### Step 1: Prepare Your Repository

Your repository is already set up with:
- `invasive_risk_dashboard_app.py` - Main application
- `fuzzy_model.py`, `analysis.py`, `paper_data.py`, `assets/` - Model code, analysis helpers, data and styles (must be committed too)
- `requirements.txt` - Python dependencies
- `.streamlit/config.toml` - Streamlit configuration
- `README.md` - Documentation

### Step 2: Push Latest Changes to GitHub

Make sure all your changes are pushed to GitHub:

```bash
cd Fuzzy_Invasive_Species_Risk_Assessment_Tool
git add -A
git commit -m "Ready for Streamlit Cloud deployment"
git push origin main
```

### Step 3: Deploy on Streamlit Cloud

1. **Go to Streamlit Cloud:**
   - Visit [share.streamlit.io](https://share.streamlit.io/)
   - Sign in with your GitHub account

2. **Create New App:**
   - Click "New app" button
   - Select your GitHub repository: `Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool`
   - Choose the branch: `main`
   - Set the main file path: `invasive_risk_dashboard_app.py`

3. **Deploy:**
   - Click "Deploy!" button
   - Wait for deployment to complete (usually takes 1-2 minutes)

4. **Share Your App:**
   - Copy the deployed URL (it will be something like `https://[your-app-name].streamlit.app`)
   - Share it with others!

## Your Deployment URL

Once deployed, your app will be available at:
```
https://<your-app-name>.streamlit.app
```

## Configuration

### Streamlit Config (`config.toml`)

The `.streamlit/config.toml` file is already configured with:

- **Theme:** primary colour teal (#0f766e), background #f8fafc, text #0f172a
- **UI settings:**
  - Minimal toolbar (`[client] toolbarMode = "minimal"`)
  - Sidebar navigation enabled
  - `showErrorDetails = "none"`: visitors see a generic error message; the full traceback goes to the
    server log (on Streamlit Cloud: *Manage app* → logs). Set it to `"full"` while debugging locally.

### Requirements (`requirements.txt`)

The `requirements.txt` includes:
- `streamlit==1.50.0` - Web framework. The app uses `st.navigation`, so older versions will not run it.
- `fpdf2` - PDF reports

## App Features on Streamlit Cloud

Once deployed, your app will have:

- **8 Pages:**
  1. Home (`/home`) - introduction
  2. Model selection (`/models`) - Models I, II and III
  3. Input data (`/inputs`) - biological traits, as single ratings, ranges or several experts
  4. Results (`/results`) - risk level, calculation steps, membership charts, model comparison,
     sensitivity, a shareable link, and PDF, Markdown and CSV downloads
  5. Batch assessment (`/batch`) - assess a CSV of species, and validate against known levels
  6. Model analysis (`/analysis`) - consistency check, global sensitivity, calibration
  7. Published results (`/existing`) - results reported in the paper
  8. Contact (`/contact`) - opens a pre-filled GitHub issue

- **Shareable links:** a result's URL reopens it, e.g. `https://<your-app>.streamlit.app/results?sf=100&...`
- **Network access:** the optional GRIIS lookup on the results page calls `https://api.gbif.org`. Streamlit Cloud allows this; on a server without internet access the rest of the app still works and the lookup reports that GBIF could not be reached.
- **Dark mode** switch in the sidebar
- **Responsive layout** for desktop, tablet and mobile

## Useful Links

After deployment, share these with your users:

- **Live App:** `https://[your-app-name].streamlit.app`
- **GitHub Repository:** `https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool`
- **Research Paper:** `https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species`

## Monitoring Your Deployment

After deployment, you can:

1. **View Logs:**
   - Click on your app in Streamlit Cloud dashboard
   - View recent logs and activity

2. **Check App Health:**
   - Monitor resource usage
   - Check for any errors

3. **Update Your App:**
   - Simply push changes to GitHub `main` branch
   - Streamlit Cloud automatically redeploys

## Troubleshooting

### App won't deploy?

1. Check that `requirements.txt` is in the root directory
2. Verify `invasive_risk_dashboard_app.py` is the correct filename
3. Check GitHub repository is public
4. Review deployment logs in Streamlit Cloud dashboard

### Dependencies not installing?

Make sure `requirements.txt` has correct package names:
```
streamlit==1.50.0
fpdf2>=2.7,<3
```

### App runs locally but not on Streamlit Cloud?

- Check for hardcoded file paths (use relative paths instead)
- Ensure all imports are in `requirements.txt`
- Verify your code doesn't use local files

## Tips for Success

1. **Use Relative Imports:** Always use relative paths for any files
2. **Add Comments:** Document your code for maintenance
3. **Test Locally First:** Run `streamlit run invasive_risk_dashboard_app.py` locally before deploying
4. **Monitor Resource Usage:** Keep an eye on your app's memory and CPU usage
5. **Get Feedback:** Share the link and gather user feedback for improvements

## Continuous Deployment

Every time you push to the `main` branch on GitHub:
1. Streamlit Cloud automatically detects the changes
2. Your app automatically redeploys
3. Users always see the latest version

## Need Help?

- **Streamlit Cloud Docs:** [docs.streamlit.io/streamlit-cloud](https://docs.streamlit.io/streamlit-cloud)
- **Streamlit Community:** [discuss.streamlit.io](https://discuss.streamlit.io)
- **Contact Form:** Use the Contact Us page in your deployed app

## Deployment Checklist

Before deploying, verify:

- `requirements.txt` exists with all dependencies
- `.streamlit/config.toml` is configured
- `invasive_risk_dashboard_app.py` is the main file
- All changes are pushed to GitHub
- GitHub repository is public
- App runs locally without errors

## Congratulations!

Your Invasive Species Risk Assessment Dashboard is ready to deploy and share with the world!

---

**Questions?** Check the FAQ in the Contact Us page or open an issue on GitHub!
