"""Tests for the Weed Risk Assessment and the climate match."""

import io
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from invasive_risk import climate  # noqa: E402
from invasive_risk import weed_risk_assessment as wra  # noqa: E402

# One published HPWRA assessment (plantpono.org) for each combination of the
# climate answers 2.01 and 2.02: (species, published total, answers)
with open(os.path.join(ROOT, "tests", "fixtures", "wra_published.json"), encoding="utf-8") as f:
    PUBLISHED = json.load(f)


# ---------------------------------------------------------------------------
# Weed Risk Assessment
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("combo", sorted(PUBLISHED))
def test_wra_reproduces_published_totals(combo):
    species, total, answers = PUBLISHED[combo]
    assert wra.score(answers)["total"] == total, species


def test_wra_covers_every_climate_combination():
    assert len(PUBLISHED) == 9
    assert len(wra.QUESTIONS) == 49


def test_wra_multiplier_and_rounding():
    base = {"2.01": 0, "2.02": 2, "3.01": "y"}
    assert wra.multiplier(base) == 0.5
    assert wra.score(base)["total"] == 0                       # 0.5 rounds down
    assert wra.score({**base, "3.05": "y"})["total"] == 1      # 0.5 + 0.5
    assert wra.multiplier({"2.01": 2, "2.02": 2}) == 2
    assert wra.multiplier({}) == 2                              # no climate data: worst case


def test_wra_domestication_and_repeated_introductions():
    # 1.02 and 1.03 count only for highly domesticated species
    assert wra.score({"1.01": "n", "1.02": "y", "1.03": "y"})["total"] == 0
    assert wra.score({"1.01": "y", "1.02": "y", "1.03": "y"})["total"] == -1
    # 2.05 is scored through 3.01 when the species has not naturalized
    assert wra.score({"2.05": "y", "3.01": "n"})["total"] == -2
    assert wra.score({"2.05": "?", "3.01": "n"})["total"] == -1
    assert wra.score({"2.05": "y", "3.01": "y", "2.01": 1, "2.02": 2})["total"] == 1


def test_wra_outcomes_and_validity():
    assert wra.outcome(0)[0] == "Low risk"
    assert wra.outcome(1)[0] == "Evaluate"
    assert wra.outcome(6)[0] == "Evaluate"
    assert wra.outcome(7)[0] == "High risk"
    r = wra.score({"1.01": "n", "2.03": "y", "4.01": "y", "4.02": "n"})
    assert not r["valid"]
    full = {**{f"6.0{i}": "n" for i in range(1, 7)}, "1.01": "n", "2.03": "y", "4.01": "y", "4.02": "n"}
    assert wra.score(full)["valid"]
    assert wra.score({"6.07": "4+"})["total"] == -1


# ---------------------------------------------------------------------------
# Climate match
# ---------------------------------------------------------------------------
def _png(points, size=512):
    from PIL import Image

    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for col, row in points:
        im.putpixel((col, row), (255, 0, 0, 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_tile_points_maps_pixels_to_coordinates():
    # Zoom 1, tile x=2, y=0 covers 0 to 90 E and 90 to 0 N
    (lat, lon), = climate.tile_points(_png([(0, 0)]), 2, 0)
    assert lat == pytest.approx(90 - 90 / 1024) and lon == pytest.approx(90 / 1024)
    (lat, lon), = climate.tile_points(_png([(511, 511)]), 3, 1)
    assert lat == pytest.approx(-90 + 90 / 1024) and lon == pytest.approx(180 - 90 / 1024)


def _region(lat0, lat1, lon0, lon1, step=0.5):
    return [(la, lo) for la in np.arange(lat0, lat1, step) for lo in np.arange(lon0, lon1, step)]


def test_sri_lanka_grid():
    g = climate.grid()
    assert 200 < len(g.sri_lanka()) < 300
    lat, lon = g.centre(g.sri_lanka())
    assert lat.min() > 5.7 and lat.max() < 9.95 and lon.min() > 79.5 and lon.max() < 82.2


def test_envelope_tropical_versus_temperate():
    tropical = climate.envelope_match(_region(5, 20, 95, 110))      # Indochina
    temperate = climate.envelope_match(_region(45, 55, 0, 15))      # central Europe
    assert tropical["match"] > 0.3 and tropical["wra_201"] >= 1
    assert temperate["match"] == 0 and temperate["wra_201"] == 0
    assert len(tropical["map"]) == len(climate.grid().sri_lanka())
    assert {"Variable", "Species range", "Sri Lanka", "Sri Lanka inside"} <= set(tropical["variables"][0])


def test_envelope_ignores_records_in_sri_lanka():
    assert climate.envelope_match(_region(6, 9.5, 80, 81.8)) is None
    few = climate.envelope_match([(10.0, 76.5), (11.0, 77.0)])
    assert few["too_few"]


def test_climate_match_with_fake_gbif():
    def fetch(url):
        if "species/match" in url:
            return {"matchType": "EXACT", "canonicalName": "Testus plantus", "scientificName": "Testus plantus L.",
                    "family": "Testaceae", "usageKey": 1, "rank": "SPECIES"}
        return {"count": 1234}

    # Records across tropical Asia: x=3 is 90 to 180 E, y=0 is 90 to 0 N
    pixels = [(c, r) for c in range(10, 120, 4) for r in range(400, 480, 4)]

    def tile(url):
        return _png(pixels) if "/1/3/0@" in url else _png([])

    report, problem = climate.climate_match("Testus plantus", fetch=fetch, fetch_tile=tile)
    assert problem is None
    assert report["total"] == 1234 and report["name"]["canonical"] == "Testus plantus"
    assert 0 <= report["match"] <= report["near"] <= 1

    report, problem = climate.climate_match("Testus plantus", fetch=fetch, fetch_tile=lambda url: _png([]))
    assert report is None and "too few" in problem


def test_climate_match_unknown_name_and_offline():
    assert climate.climate_match("Nonsense", fetch=lambda url: {"matchType": "NONE"})[0] is None

    def offline(url):
        raise OSError("no network")

    report, problem = climate.climate_match("Lantana camara", fetch=offline)
    assert report is None and "could not be reached" in problem
