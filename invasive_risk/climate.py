"""Climate match between a species' known range and Sri Lanka.

Extension (not in the paper). A BIOCLIM-style climatic envelope (Busby 1991):
the places where GBIF has records of the species are placed on the WorldClim 2.1
10-minute grid, and for six bioclimatic variables the envelope is the 1st
to 99th percentile of the values where the species is recorded. A Sri Lankan
grid cell matches when all six of its values fall inside the envelope.

This answers the climate questions of weed risk assessment (question 2.01 of
the Australian WRA) and is shown as separate evidence: the paper's model has
no climate input, and adding one as a factor would need agreed weights.

Data: data/climate_10m.npz, built by scripts/build_climate.py from WorldClim 2.1
(Fick & Hijmans 2017, CC BY 4.0). Where the species is recorded:
GBIF's occurrence density maps (api.gbif.org), which receive only the species
name and its GBIF key.
"""

import io
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from .griis import _HEADERS, _get, fetch_json, match_name

DATA = Path(__file__).resolve().parent.parent / "data" / "climate_10m.npz"
CELLS_PER_DEGREE = 6  # 10 arc-minutes
MAP_API = "https://api.gbif.org/v2/map/occurrence/density"
TILE_ZOOM = 1

VARIABLE_NAMES = {
    "bio1": ("Annual mean temperature", "°C"),
    "bio5": ("Warmest month, maximum temperature", "°C"),
    "bio6": ("Coldest month, minimum temperature", "°C"),
    "bio12": ("Annual rainfall", "mm"),
    "bio14": ("Driest month rainfall", "mm"),
    "bio15": ("Rainfall seasonality (CV)", "%"),
}
# Sri Lanka on the 10' grid: everything west of 79.5° E or north of 9.9° N
# inside this box is the Indian coast (Rameswaram, Point Calimere)
SRI_LANKA_BOX = (5.7, 9.9, 79.5, 82.2)  # lat min, lat max, lon min, lon max
# Percentiles. 2.5-97.5 left out the hottest Sri Lankan lowlands for pantropical
# invaders (Lantana camara 44%); 1-99 gives 69-79% for them and 0% for temperate
# species (Ulex europaeus, Cytisus scoparius, Abies fraseri).
ENVELOPE = (1, 99)
MIN_CELLS = 15                            # fewer occupied cells: too little to judge
# Records of where the species grows (living collections in gardens are left out)
BASIS = ["HUMAN_OBSERVATION", "PRESERVED_SPECIMEN", "OBSERVATION", "OCCURRENCE",
         "MACHINE_OBSERVATION", "MATERIAL_SAMPLE"]


class ClimateGrid:
    def __init__(self, path=DATA):
        d = np.load(path)
        self.shape = tuple(int(x) for x in d["shape"])
        land = np.unpackbits(d["land"])[: self.shape[0] * self.shape[1]].astype(bool)
        self.row_of = np.full(land.size, -1, dtype=np.int64)
        self.row_of[land] = np.arange(land.sum())
        self.names = [str(n) for n in d["names"]]
        self.values = d["values"].astype(float) / d["scales"].astype(float)

    def cells(self, lat, lon):
        """Flat grid index of each point (NaN-safe arrays)."""
        lat, lon = np.asarray(lat, float), np.asarray(lon, float)
        i = np.clip(np.floor((90 - lat) * CELLS_PER_DEGREE), 0, self.shape[0] - 1).astype(int)
        j = np.clip(np.floor((lon + 180) * CELLS_PER_DEGREE), 0, self.shape[1] - 1).astype(int)
        return i * self.shape[1] + j

    def centre(self, flat):
        i, j = np.divmod(np.asarray(flat), self.shape[1])
        return 90 - (i + 0.5) / CELLS_PER_DEGREE, -180 + (j + 0.5) / CELLS_PER_DEGREE

    def sri_lanka(self):
        """Flat indices of the Sri Lankan land cells."""
        lat0, lat1, lon0, lon1 = SRI_LANKA_BOX
        i0, i1 = int((90 - lat1) * CELLS_PER_DEGREE), int(np.ceil((90 - lat0) * CELLS_PER_DEGREE))
        j0, j1 = int((lon0 + 180) * CELLS_PER_DEGREE), int(np.ceil((lon1 + 180) * CELLS_PER_DEGREE))
        flat = (np.arange(i0, i1)[:, None] * self.shape[1] + np.arange(j0, j1)[None, :]).ravel()
        return flat[self.row_of[flat] >= 0]


@lru_cache(maxsize=1)
def grid():
    return ClimateGrid()


def fetch_bytes(url, timeout=60, attempts=3):
    """GET a URL as bytes (GBIF map tiles), retrying briefly if the connection drops."""
    req = urllib.request.Request(url, headers=_HEADERS)
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https host)
                return resp.read()
        except OSError:
            if i == attempts - 1:
                raise
            time.sleep(1.5 * (i + 1))


def tile_points(png, x, y, zoom=TILE_ZOOM):
    """Centres (lat, lon) of the pixels with records in one EPSG:4326 density tile."""
    from PIL import Image

    alpha = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[..., 3]
    rows, cols = np.nonzero(alpha)
    span = 180 / 2 ** zoom                        # degrees covered by one tile
    h, w = alpha.shape
    lat = 90 - (y + (rows + 0.5) / h) * span
    lon = -180 + (x + (cols + 0.5) / w) * span
    return list(zip(lat.tolist(), lon.tolist()))


def occurrences(key, fetch_tile=fetch_bytes, workers=8):
    """Where GBIF has records of the taxon: pixel centres of its density map.

    GBIF's map tiles are small and fast, unlike pages of raw records. At zoom 1
    (EPSG:4326, 512-pixel tiles) a pixel is about 10.5 arc-minutes, close to the
    climate grid. Returns [(lat, lon)].
    """
    query = urllib.parse.urlencode({"srs": "EPSG:4326", "taxonKey": key, "style": "classic.point",
                                    "basisOfRecord": BASIS}, doseq=True)
    tiles = [(x, y) for x in range(2 ** (TILE_ZOOM + 1)) for y in range(2 ** TILE_ZOOM)]

    def one(xy):
        x, y = xy
        png = fetch_tile(f"{MAP_API}/{TILE_ZOOM}/{x}/{y}@1x.png?{query}")
        return tile_points(png, x, y) if png else []

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [p for pts in pool.map(one, tiles) for p in pts]


def in_sri_lanka(lat, lon):
    lat0, lat1, lon0, lon1 = SRI_LANKA_BOX
    return lat0 <= lat <= lat1 and lon0 <= lon <= lon1


def envelope_match(points, g=None):
    """Climate match of Sri Lanka against the envelope of the given points.

    points: [(lat, lon)]. Records in Sri Lanka itself are left out, so the
    result says whether its climate matches the rest of the species' range.
    """
    g = g or grid()
    pts = [(la, lo) for la, lo in points if not in_sri_lanka(la, lo)]
    if not pts:
        return None
    flat = np.unique(g.cells(*zip(*pts)))
    rows = g.row_of[flat]
    rows = rows[rows >= 0]                       # records on land with climate data
    if len(rows) < MIN_CELLS:
        return {"cells": int(len(rows)), "too_few": True}
    sp = g.values[rows]
    lo, hi = np.percentile(sp, ENVELOPE, axis=0)
    sl_flat = g.sri_lanka()
    sl = g.values[g.row_of[sl_flat]]
    inside = (sl >= lo) & (sl <= hi)
    n_inside = inside.sum(axis=1)
    lat, lon = g.centre(sl_flat)
    variables = []
    for k, name in enumerate(g.names):
        label, unit = VARIABLE_NAMES[name]
        variables.append({
            "Variable": label, "Unit": unit,
            "Species range": f"{lo[k]:.0f} to {hi[k]:.0f}" if unit == "mm" else f"{lo[k]:.1f} to {hi[k]:.1f}",
            "Sri Lanka": (f"{sl[:, k].min():.0f} to {sl[:, k].max():.0f}" if unit == "mm"
                          else f"{sl[:, k].min():.1f} to {sl[:, k].max():.1f}"),
            "Sri Lanka inside": f"{inside[:, k].mean():.0%}",
        })
    match = float((n_inside == len(g.names)).mean())
    return {
        "cells": int(len(rows)),
        "too_few": False,
        "match": match,
        "near": float((n_inside >= len(g.names) - 1).mean()),
        "variables": variables,
        "map": [{"lat": float(a), "lon": float(b), "inside": int(n)} for a, b, n in zip(lat, lon, n_inside)],
        "wra_201": 2 if match >= 0.4 else 1 if match >= 0.1 else 0,   # suggestion only
        "wra_202": 2 if len(rows) >= 100 else 1 if len(rows) >= 30 else 0,
    }


def climate_match(name, fetch=fetch_json, fetch_tile=fetch_bytes, g=None):
    """Look the species up on GBIF and compare its climate with Sri Lanka's.

    Returns (report, problem). report adds "name", "records" and "total" to
    the envelope_match() result.
    """
    try:
        m = match_name(name, fetch)
        if not m:
            return None, f"GBIF does not recognise '{name}' as a plant species name."
        if m["rank"] not in ("SPECIES", "SUBSPECIES", "VARIETY", "FORM"):
            return None, f"'{name}' matches the {m['rank'].lower()} {m['canonical']}; give a species name."
        total = _get(fetch, "occurrence/search", taxonKey=m["key"], hasCoordinate="true",
                     basisOfRecord=BASIS, limit=0).get("count", 0)
        points = occurrences(m["key"], fetch_tile) if total else []
    except OSError as e:
        return None, f"GBIF could not be reached ({e}). Try again later."
    out = envelope_match(points, g)
    if out is None or out["too_few"]:
        n = 0 if out is None else out["cells"]
        return None, (f"GBIF has too few mapped records of *{m['scientific']}* outside Sri Lanka "
                      f"({n} grid cells; at least {MIN_CELLS} are needed) to describe its climate.")
    out.update({"name": m, "total": total})
    return out, None
