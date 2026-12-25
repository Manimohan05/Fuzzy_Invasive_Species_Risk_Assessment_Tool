"""Build data/climate_10m.npz from WorldClim 2.1 bioclimatic variables.

Run once, offline. Download the 10-minute bioclimatic variables from
https://www.worldclim.org/data/worldclim21.html (wc2.1_10m_bio.zip), unzip
them, then run:

    python scripts/build_climate.py <folder with wc2.1_10m_bio_*.tif>

Needs tifffile (pip install tifffile imagecodecs); the app itself only needs
numpy. WorldClim data: Fick & Hijmans (2017), licence CC BY 4.0.
"""
import sys
from pathlib import Path

import numpy as np
import tifffile

# (WorldClim variable, stored name, scale applied before rounding to int16)
VARIABLES = [
    (1, "bio1", 10),    # annual mean temperature, deg C
    (5, "bio5", 10),    # maximum temperature of the warmest month, deg C
    (6, "bio6", 10),    # minimum temperature of the coldest month, deg C
    (12, "bio12", 1),   # annual precipitation, mm
    (14, "bio14", 1),   # precipitation of the driest month, mm
    (15, "bio15", 10),  # precipitation seasonality, coefficient of variation
]


def main(folder):
    folder = Path(folder)
    layers = []
    for number, _, scale in VARIABLES:
        a = tifffile.imread(folder / f"wc2.1_10m_bio_{number}.tif").astype(np.float64)
        a[a < -1e30] = np.nan
        layers.append((a, scale))
    land = np.all([~np.isnan(a) for a, _ in layers], axis=0)
    values = np.stack([np.round(a[land] * s) for a, s in layers], axis=1).astype(np.int16)
    out = Path(__file__).resolve().parent.parent / "data" / "climate_10m.npz"
    np.savez_compressed(
        out,
        land=np.packbits(land.ravel()),
        shape=np.array(land.shape),
        values=values,
        names=np.array([n for _, n, _ in VARIABLES]),
        scales=np.array([s for _, _, s in VARIABLES]),
    )
    print(f"{out}: {land.sum()} land cells, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
