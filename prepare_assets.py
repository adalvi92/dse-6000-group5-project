"""
One-time setup (run in Colab from the project folder, then commit the outputs).

1. Saves a small 2024 county boundary file -> data/geo/counties_2024_20m.geojson
   (the app reads it locally instead of downloading the Census shapefile at every start).
2. Task 3 verification: compares our county-summed, employment-weighted weekly wage with the
   official BLS national total (US000, private ownership own_code 5) for each sector
   -> data/processed/task3_verification.csv
"""

import io
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

ROOT = Path.cwd()
GEO_DIR = ROOT / "data" / "geo"
PROC = ROOT / "data" / "processed"
GEO_DIR.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------- 1. county boundaries
url = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_20m.zip"
counties = gpd.read_file(url)[["GEOID", "NAME", "STATEFP", "geometry"]]
counties = counties[counties["STATEFP"] <= "56"].to_crs(epsg=4326)     # 50 states + DC
counties.to_file(GEO_DIR / "counties_2024_20m.geojson", driver="GeoJSON")

qcew = pd.read_csv(PROC / "qcew_county_clean.csv", dtype={"area_fips": str})
missing = set(qcew["area_fips"].str.zfill(5)) - set(counties["GEOID"])
print(f"Counties saved: {len(counties):,} | QCEW counties without a boundary: {len(missing)}")

# ----------------------------------------------------------------- 2. Task 3 verification
SECTORS = {
    "51": "Information (Tech & Media)",
    "31_33": "Manufacturing",
    "44_45": "Retail Trade",
    "62": "Healthcare & Social Assistance",
    "72": "Accommodation & Food Services",
}
ours = pd.read_csv(PROC / "qcew_industry_weighted_vs_unweighted.csv").set_index("industry_label")
headers = {"User-Agent": "Mozilla/5.0 (DSE 6000 student project)"}

rows = []
for code, label in SECTORS.items():
    response = requests.get(f"https://data.bls.gov/cew/data/api/2024/a/industry/{code}.csv",
                            headers=headers, timeout=120)
    response.raise_for_status()
    bls = pd.read_csv(io.StringIO(response.text), dtype={"area_fips": str, "own_code": str})
    us = bls[(bls["area_fips"] == "US000") & (bls["own_code"] == "5")].iloc[0]
    o = ours.loc[label]
    bls_weekly = us["total_annual_wages"] / (52 * us["annual_avg_emplvl"])
    rows.append({
        "industry_label": label,
        "our_weekly": o["weighted_avg"],
        "bls_weekly": bls_weekly,
        "bls_published_weekly": us["annual_avg_wkly_wage"],
        "difference": o["weighted_avg"] - bls_weekly,
        "difference_pct": 100 * (o["weighted_avg"] / bls_weekly - 1),
        "our_employment": o["total_emp"],
        "bls_employment": us["annual_avg_emplvl"],
        "emp_coverage_pct": 100 * o["total_emp"] / us["annual_avg_emplvl"],
        "wage_coverage_pct": 100 * o["total_wages"] / us["total_annual_wages"],
    })

verification = pd.DataFrame(rows)
verification.to_csv(PROC / "task3_verification.csv", index=False)
print(verification.round(1).to_string(index=False))
