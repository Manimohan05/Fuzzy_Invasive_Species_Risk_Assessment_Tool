"""Invasive alien plant risk assessment: the fuzzy linguistic models of
Peiris, Chakraverty, Perera & Ranwala (2017) and the tools built around them.

Nothing in this package depends on Streamlit except charts.py (Altair), so the
models can be used from scripts and notebooks:

    from invasive_risk.fuzzy_model import assess
    assess(100, 10000, 12, 3, "Medium", "Medium", "High", "Medium", model="II")["risk"]
"""
