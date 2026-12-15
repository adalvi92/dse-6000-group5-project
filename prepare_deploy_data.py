"""
One-time preparation before deploying (run in Colab from the repo folder):
    !python prepare_deploy_data.py

1. Saves 2024 county boundaries as data/counties_2024_20m.geojson so the app
   does not download a shapefile every time it starts.
2. Task 3 verification: compares our county-summed, employment-weighted weekly wage
   with the official BLS national (US000) private-sector row for each sector.
   Saves data/processed/task3_verification.csv (the app shows it automatically).
"""
from io import StringIO
from pathlib import Path

import geopandas as gpd
import pandas as pd

from fetch_bls_data import create_session  # same BLS-friendly headers as the starter script

ROOT = Path(__file__).resolve().parent
DATA, PROC = ROOT / "data", ROOT / "data" / "processed"
qcew = pd.read_csv(PROC / "qcew_county_clean.csv", dtype={"area_fips": str})
qcew_fips = set(qcew["area_fips"].str.zfill(5))

# ---------------------------------------------------------------- 1. county GeoJSON
out = DATA / "counties_2024_20m.geojson"
for res in ["20m", "5m", "500k"]:
    url = f"https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_{res}.zip"
    counties = gpd.read_file(url)[["GEOID", "NAME", "STATEFP", "geometry"]].to_crs(epsg=4326)
    missing = qcew_fips - set(counties["GEOID"])
    print(f"{res}: {len(counties):,} counties, {len(missing)} QCEW counties not matched")
    if not missing:
        counties.to_file(out, driver="GeoJSON")
        print(f"Saved {out} ({out.stat().st_size / 1e6:.1f} MB) using the {res} file")
        break
else:
    raise SystemExit("No boundary file matched every county - send this output to FordLLM.")

# ---------------------------------------------------------------- 2. Task 3 verification
CODES = {
    "Information (Tech & Media)": "51",
    "Manufacturing": "31_33",
    "Retail Trade": "44_45",
    "Healthcare & Social Assistance": "62",
    "Accommodation & Food Services": "72",
}
rows = []
with create_session() as session:
    for label, code in CODES.items():
        url = f"https://data.bls.gov/cew/data/api/2024/a/industry/{code}.csv"
        raw = pd.read_csv(StringIO(session.get(url, timeout=60).text), dtype={"area_fips": str})
        us = raw[(raw["area_fips"] == "US000") & (raw["own_code"].astype(int) == 5)].iloc[0]
        g = qcew[qcew["industry_label"] == label]
        county_emp = g["annual_avg_emplvl"].sum()
        county_wkly = g["total_annual_wages"].sum() / (52 * county_emp)
        rows.append(dict(
            industry_label=label,
            county_emp=county_emp, us000_emp=us["annual_avg_emplvl"],
            emp_coverage_pct=100 * county_emp / us["annual_avg_emplvl"],
            county_total_wages=g["total_annual_wages"].sum(), us000_total_wages=us["total_annual_wages"],
            county_weighted_wkly=county_wkly, us000_wkly=us["annual_avg_wkly_wage"],
            diff_dollars=county_wkly - us["annual_avg_wkly_wage"],
            diff_pct=100 * (county_wkly / us["annual_avg_wkly_wage"] - 1)))
        print(f"{label}: ours ${county_wkly:,.0f} vs BLS US000 ${us['annual_avg_wkly_wage']:,.0f}")

verify = pd.DataFrame(rows)
verify.to_csv(PROC / "task3_verification.csv", index=False)
print("Saved data/processed/task3_verification.csv")
print(verify[["industry_label", "emp_coverage_pct", "county_weighted_wkly", "us000_wkly", "diff_pct"]].round(1))
