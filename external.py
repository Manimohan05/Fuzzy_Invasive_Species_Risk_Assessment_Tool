"""Invasion history elsewhere, from the Global Register of Introduced and
Invasive Species (GRIIS) country checklists published through GBIF.

Extension (not in the paper). A record of invasion elsewhere is the strongest
single predictor in weed risk assessment (e.g. the Australian WRA), and the
paper's model has no such input, so this is shown as separate evidence and
does not change the risk level.

Only the species name is sent, to the public GBIF API (api.gbif.org); no key
or account is needed. Every function takes a `fetch` callable so tests can
run without the network.
"""

import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.gbif.org/v1"
GRIIS_TITLE = "Global Register of Introduced and Invasive Species"
_HEADERS = {"User-Agent": "invasive-species-risk-tool/2.0 (Streamlit app)"}


def fetch_json(url, timeout=30, attempts=3):
    """GET a GBIF URL as JSON, retrying briefly if the connection drops."""
    req = urllib.request.Request(url, headers=_HEADERS)
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https host)
                return json.load(resp)
        except OSError:
            if i == attempts - 1:
                raise
            time.sleep(1.5 * (i + 1))


def _get(fetch, path, **params):
    query = urllib.parse.urlencode(params, doseq=True)
    return fetch(f"{API}/{path}?{query}" if query else f"{API}/{path}")


def match_name(name, fetch=fetch_json):
    """GBIF backbone match. Returns {"canonical", "scientific", "family", "key"} or None."""
    d = _get(fetch, "species/match", name=name, kingdom="Plantae")
    if d.get("matchType") in (None, "NONE", "HIGHERRANK") or "canonicalName" not in d:
        return None
    return {"canonical": d["canonicalName"], "scientific": d.get("scientificName", d["canonicalName"]),
            "family": d.get("family", ""), "key": d.get("usageKey"), "match": d.get("matchType"),
            "rank": d.get("rank", "")}


def griis_datasets(fetch=fetch_json):
    """{dataset key: country or region} for every GRIIS checklist on GBIF."""
    # The search ranks the GRIIS checklists first, then tens of thousands of
    # loosely matching datasets: stop at the first page without a GRIIS title.
    out, offset = {}, 0
    while True:
        d = _get(fetch, "dataset/search", q=GRIIS_TITLE, type="CHECKLIST", limit=300, offset=offset)
        found = 0
        for r in d.get("results", []):
            title = r.get("title", "")
            if title.startswith(GRIIS_TITLE):
                found += 1
                place = re.sub(r"^[\s\-–:]+", "", title[len(GRIIS_TITLE):]).strip()
                out[r["key"]] = place or title
        offset += 300
        if not found or d.get("endOfRecords", True) or offset >= d.get("count", 0):
            return out


def _griis_entries(canonical, datasets, fetch):
    hits, offset = [], 0
    while True:
        d = _get(fetch, "species/search", q=canonical, rank="SPECIES", limit=1000, offset=offset)
        for r in d.get("results", []):
            if r.get("datasetKey") in datasets and r.get("canonicalName", "").lower() == canonical.lower():
                hits.append(r)
        offset += 1000
        if d.get("endOfRecords", True) or offset >= d.get("count", 0):
            return hits


def _entry_status(entry, datasets, fetch):
    try:
        v = fetch(f"{API}/species/{entry['key']}/verbatim")
    except OSError:
        return {"Country or region": datasets[entry["datasetKey"]], "Locality": "", "Establishment": "",
                "Invasive": "Status unavailable"}
    ext = v.get("extensions", {})
    profile = (ext.get("http://rs.gbif.org/terms/1.0/SpeciesProfile") or [{}])[0]
    dist = (ext.get("http://rs.gbif.org/terms/1.0/Distribution") or [{}])[0]
    invasive = str(profile.get("http://rs.gbif.org/terms/1.0/isInvasive", "")).strip().lower()
    return {
        "Country or region": datasets[entry["datasetKey"]],
        "Locality": dist.get("http://rs.tdwg.org/dwc/terms/locality", ""),
        "Establishment": dist.get("http://rs.tdwg.org/dwc/terms/establishmentMeans", "").capitalize(),
        "Invasive": "Yes" if invasive in ("invasive", "yes", "true") else "Not recorded",
    }


def invasion_history(name, fetch=fetch_json, workers=12, datasets=None):
    """Look a species up in GRIIS. Returns (report, problem).

    report: {"name": match dict, "rows": [...], "countries": n, "invasive": n}
    datasets: the result of griis_datasets(), if already known (it is cached by the app).
    """
    try:
        m = match_name(name, fetch)
        if not m:
            return None, f"GBIF does not recognise '{name}' as a plant species name."
        if m["rank"] not in ("SPECIES", "SUBSPECIES", "VARIETY", "FORM"):
            return None, f"'{name}' matches the {m['rank'].lower()} {m['canonical']}; give a species name."
        datasets = datasets or griis_datasets(fetch)
        entries = _griis_entries(m["canonical"], datasets, fetch)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(lambda e: _entry_status(e, datasets, fetch), entries))
    except OSError as e:  # URLError, timeouts
        return None, f"GBIF could not be reached ({e}). Try again later."
    rows.sort(key=lambda r: (r["Invasive"] != "Yes", r["Country or region"], r["Locality"]))
    places = {r["Country or region"] for r in rows}
    invasive = {r["Country or region"] for r in rows if r["Invasive"] == "Yes"}
    return {"name": m, "rows": rows, "countries": len(places), "invasive": len(invasive)}, None
