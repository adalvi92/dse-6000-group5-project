# Same Sector, Different Paycheck: Project Guide and Video Script

**DSE 6000, Group 5: Final Project (U.S. Labor Market Data Story with Plotly Dash)**
**Team:** Akshay Dalvi, Akriti Mahto, Donzelle Collins, Nikhil Pillai

> This document explains the whole project (data, cleaning, analysis, charts, model and deployment) and contains the video script. It is written so that anyone on the team can explain any part of the project.

---

## Contents
1. [Project overview](#1-project-overview)
2. [Team and roles](#2-team-and-roles)
3. [Research questions and hypotheses](#3-research-questions-and-hypotheses)
4. [Data sources](#4-data-sources)
5. [How the project is built](#5-how-the-project-is-built)
6. [Task 2: Data cleaning and preparation](#6-task-2-data-cleaning-and-preparation)
7. [Task 3: Typical county vs. typical worker](#7-task-3-typical-county-vs-typical-worker)
8. [Task 4: The Dash app, tab by tab](#8-task-4-the-dash-app-tab-by-tab)
9. [Task 5: Predictive model](#9-task-5-predictive-model)
10. [Deployment on Google Cloud](#10-deployment-on-google-cloud)
11. [How to run and reproduce](#11-how-to-run-and-reproduce)
12. [Key findings and limitations](#12-key-findings-and-limitations)
13. [Rubric coverage](#13-rubric-coverage)
14. [Glossary](#14-glossary)
15. [Video script](#15-video-script)
16. [Recording and submission checklist](#16-recording-and-submission-checklist)

---

## 1. Project overview

**Central question:** *Is a well-paying sector well-paying everywhere and for everyone, or do location and occupation shape what workers actually earn?*

**Lens:** Industry Spotlight, with geography blended in. We compare five private-sector industries:

| Sector (NAICS) | Why it's interesting |
| --- | --- |
| Information / Tech & Media (51) | Highest pay, concentrated in a few hubs |
| Manufacturing (31–33) | Industrial and rural regions, large workplaces |
| Healthcare & Social Assistance (62) | Present in almost every county |
| Retail Trade (44–45) | Low pay, found everywhere |
| Accommodation & Food Services (72) | Lowest pay, most exposed to shocks |

We look at these sectors from three angles:
- **Over time:** national monthly data, 2015–2025 (the 2020 pandemic, the 2021–2023 inflation surge and the 2025 government shutdown)
- **Across places:** counties, states, and metro vs. nonmetro areas (2024)
- **Across occupations:** wage percentiles for jobs linked to each sector (May 2024)

**Deliverables:** an interactive Dash app with 6 tabs and 10 distinct chart types, deployed on Google Cloud Run; a trained prediction model; a GitHub repository; and a video of 15 minutes or less.

---

## 2. Team and roles

| Member | Role | Files they own | Rubric items |
| --- | --- | --- | --- |
| **Akshay Dalvi** | Lead, time series, app and deployment | `fetch_bls_data.py` (5 added series), `charts_timeseries.py` (Charts 1, 2, 9), `app.py`, `Dockerfile`, `requirements.txt`, `prepare_assets.py`, `docs/intro_and_research_questions.md` | Intro & RQs, part of Visualizations, deployment |
| **Akriti Mahto** | Data cleaning | `notebooks/data_cleaning_final.ipynb`, `data/processed/*`, `cleaning_log.csv`, `feature_dictionary.csv`, `charts_calendermatrix.py` (Chart 6) | Data Cleaning (5 pt) |
| **Donzelle Collins** | Geography & concentration | `charts_qcew.py` (Task 3, Charts 3, 7, 8, 10), `notebooks/02_qcew_analysis.ipynb` | Task 3, Visualizations, Insights |
| **Nikhil Pillai** | Occupations & modeling | `charts_oews.py` (Charts 4, 5), `model/` (model, prediction tab), `docs/member4_occupations_modeling.md` | Model Building (5 pt), Visualizations |

---

## 3. Research questions and hypotheses

| # | Research question | Datasets | Answered by |
| --- | --- | --- | --- |
| RQ1 | Between January 2019 and December 2025, did hourly earnings in each sector grow faster or slower than prices (overall, shelter, food), and how does that line up with labor-market tightness (openings, quits)? | Time series (sector earnings, CPI, JOLTS) | Charts 1, 2, 6, 9 |
| RQ2 | Where are the highest- and lowest-paying counties in each sector, and how do California, Texas, New York and Ohio compare? | QCEW | Charts 7, 8 |
| RQ3 | How large is the gap between the typical county (unweighted median) and the typical worker (employment-weighted average), and what does it reveal about geographic concentration? | QCEW | Task 3, Charts 3, 10 |
| RQ4 | Which occupations linked to our sectors offer the most pay upside (10th vs. 90th percentile), and do metros where a job is concentrated pay more? | OEWS national + metro | Charts 4, 5 |
| RQ5 | Can sector, state and workplace size predict a county's average weekly wage? | QCEW | Prediction tab |

**Hypotheses** (things to test, not conclusions):
- **H1:** Lower-paid sectors gained the most against inflation during 2021–2023. *Supported.*
- **H2:** Information has the largest weighted-vs-unweighted gap. *Supported (+174%).*
- **H3:** Metro concentration means higher pay. *Mostly not supported (average correlation ≈ −0.05), with exceptions such as software developers.*
- **H4:** Sector and state explain most of the variation in county wages. *Partly supported (R² 0.69).*

---

## 4. Data sources

| Dataset | What it is | Coverage | Used for |
| --- | --- | --- | --- |
| **BLS time series**: CPI, CES, CPS, JOLTS | 17 monthly national series: 5 CPI categories, payrolls, private average hourly earnings, unemployment rate, 4 JOLTS flows, and **5 sector hourly-earnings series we added** | Jan 2015 – Dec 2025 | Charts 1, 2, 6, 9 |
| **QCEW** (Quarterly Census of Employment and Wages) | County employment, establishments, total wages and average weekly wage, from unemployment-insurance records | 2024 annual, 5 sectors + total | Task 3, Charts 3, 7, 8, 10, model |
| **OEWS national** (Occupational Employment and Wage Statistics) | Wage percentiles (10th–90th) by occupation | May 2024 | Chart 4 |
| **OEWS metropolitan** | The starter "ma" file mixes metro (`area_type` 4) and nonmetro (`area_type` 6) areas, so we extracted the official `MSA_M2024_dl.xlsx` from BLS `oesm24ma.zip`: 393 metros, 814 detailed occupations | May 2024 | Chart 5 |
| **Census county boundaries** | 2024 cartographic boundary file (1:20 million), saved as GeoJSON | 50 states + DC | Chart 7 map |

**The 5 series we added to `SERIES_MAP` in `fetch_bls_data.py`:**

| Series ID | Name |
| --- | --- |
| CES3000000003 | AHE_Manufacturing |
| CES4200000003 | AHE_Retail_Trade |
| CES5000000003 | AHE_Information |
| CES6562000003 | AHE_Healthcare_Social_Assist |
| CES7072000003 | AHE_Accommodation_Food |

---

## 5. How the project is built

```
fetch_bls_data.py ──► data/*.csv  (raw BLS downloads)
        │
        ▼
notebooks/data_cleaning_final.ipynb ──► data/processed/*.csv  (7 cleaning steps + features)
        │
        ▼
Chart modules (each returns Plotly figures)          Model
  charts_timeseries.py      Charts 1, 2, 9            model/model.joblib
  charts_calendermatrix.py  Chart 6                   model/predict.py
  charts_qcew.py            Task 3, Charts 3,7,8,10   model/prediction_tab.py
  charts_oews.py            Charts 4, 5
        │
        ▼
app.py  (6 tabs, Dash controls, captions, insights, callbacks)  +  assets/style.css
        │
        ▼
Dockerfile ──► Google Cloud Run ──► public URL
```

**Why separate modules?** Each member's code lives in its own file, so a bug in one chart can't break the others, and each person can show "their part." `app.py` is the single entry point that imports everything and runs the whole project.

**Team workflow:** one GitHub repository and Google Colab. Each session starts by cloning or pulling the repository; work is saved with `git push` or **File → Save a copy in GitHub**. Each person works in their own notebook to avoid overwriting.

**Repository layout**

| Path | Contents |
| --- | --- |
| `fetch_bls_data.py` | Downloads raw BLS data |
| `data/` | Raw CSVs; `data/processed/` holds cleaned files; `data/geo/` holds county boundaries |
| `notebooks/` | Setup, cleaning and QCEW analysis notebooks |
| `charts_*.py` | Chart modules |
| `model/` | Trained model, prediction function, prediction tab, metrics |
| `prepare_assets.py` | One-time: county GeoJSON + Task 3 verification against BLS |
| `app.py`, `assets/style.css` | The Dash app |
| `Dockerfile`, `requirements.txt`, `.dockerignore` | Cloud Run deployment |
| `docs/` | Introduction, modeling notes, this guide |

---

## 6. Task 2: Data cleaning and preparation

The starter script already parsed dates, dropped "M13" annual averages, converted OEWS `*`/`#`/`**` markers to blanks, and dropped QCEW "N" suppressed rows. We documented **7 more steps** in `notebooks/data_cleaning_final.ipynb`, `data/processed/cleaning_log.csv`, and the app's Data & Cleaning tab.

| # | Issue | What we found | What we did and why |
| --- | --- | --- | --- |
| 1 | **Oct 2025 missing values** | 6 values missing: 5 CPI series and the unemployment rate (footnote: "2025 lapse in appropriations"). Payrolls, earnings and JOLTS are complete because employer surveys were collected later. | **Left blank, not imputed**, since any value would be invented. Used `pct_change(fill_method=None)` so pandas doesn't silently forward-fill. Lines break and the month is shaded or labelled on Charts 1, 6 and 9. Annual averages skip the month. |
| 2 | **OEWS suppression and top-coding** | Hourly columns are blank for jobs without a 2,080-hour year (e.g. teachers). Top earners hit the BLS ceiling (blank `a_pct90`/`a_mean`). In the metro file, `*` 66,119, `#` 15,483 and `**` 11,900 markers became blanks. | Used **annual** columns for cross-occupation comparisons. Added flags (`annual_only`, `hourly_only`, `topcoded`) instead of filling. Dropped blanks per chart only. |
| 3 | **Leading zeros, non-county rows, territories** | FIPS codes like `01001` turn into `1001` if read as numbers. 233 "unassigned" `xx999` rows and 345 Puerto Rico / Virgin Islands rows. | Loaded `area_fips` as **text**, zero-padded to 5 digits. Dropped 999 rows (end-anchored regex) and territories (`area_fips[:2] <= "56"`), leaving **15,318 county-industry rows** (50 states + DC). Guarded against zero or negative values before ratios. |
| 4 | **SOC hierarchy double-counting** | `o_group` mixes total, major, minor, broad and detailed rows. Summing everything overstates employment **4×**. | Split into `*_detailed` (job-level charts) and `*_major` files. **One level per chart.** |
| 5 | **Small-area outliers** | Location quotient up to 240 (nonmetro) and 366 (metro) in tiny areas. Extreme `workers_per_estab` in counties with one large employer. | Tested cutoffs of 0 / 250 / 500 / 1,000 workers. Chart 5 has an **employment-floor slider** (default 1,000). 156 extreme county rows **flagged, not deleted**. Chart 3 has an outlier view toggle. |
| 6 | **Mixed time-series units** | `value` mixes index points, $/hour, percent and thousands. | Added a `unit` column. Never plot raw values on one axis: we use index = 100, year-over-year %, or separate axes. |
| 7 | **Strings, dates and feature engineering** | Underscored labels, long metro names, `qtr == "A"`. | Cleaned labels with regex; kept annual QCEW; sorted months numerically (1–12) for the heatmap; engineered the features below. |

**Engineered features** (`data/processed/feature_dictionary.csv`)

| Feature | Formula | Meaning |
| --- | --- | --- |
| Real_Wage | hourly earnings × (CPI Dec 2025 ÷ CPI that month) | Purchasing power in Dec-2025 dollars (blank in Oct 2025) |
| quits_to_layoffs | JOLTS quits ÷ layoffs & discharges | Above 1 means workers quit faster than they're laid off (bargaining power) |
| workers_per_estab | employment ÷ establishments | Typical workplace size in a county and sector |
| spread_ratio | a_pct90 ÷ a_pct10 | Career pay upside within a job |
| pay_skew | a_mean ÷ a_median | Above 1 means high earners pull the average up |
| Metro Pay Premium | metro median ÷ U.S. median − 1 (joined on `occ_code`) | Same job, metro vs. national pay |

---

## 7. Task 3: Typical county vs. typical worker

**Two ways to summarize county wages**
- **Unweighted county median** (*typical county*): every county gets one vote.
- **Employment-weighted average** (*typical worker*): Σ total_annual_wages ÷ (52 × Σ annual_avg_emplvl). Large counties count in proportion to their workers.

*Example from the assignment:* County A has 10 workers at $500/week and County B has 990 workers at $1,500/week. Unweighted = $1,000; weighted = $1,490.

**Results** (after removing Total_All_Industries and 000/999 rows; code in `calculate_task3()` in `charts_qcew.py`):

| Sector | Counties | Typical county (median) | Typical worker (weighted) | Gap | Jobs in top 5% of counties |
| --- | --- | --- | --- | --- | --- |
| Information | 2,279 | $1,238 | $3,394 | **+174%** | 76% |
| Accommodation & Food | 2,270 | $412 | $574 | +39% | 50% |
| Manufacturing | 2,719 | $1,212 | $1,631 | +35% | 45% |
| Retail Trade | 3,061 | $642 | $799 | +24% | 51% |
| Healthcare | 1,846 | $1,033 | $1,250 | +21% | 51% |

**Interpretation:** Information's workers are concentrated in a few high-wage hubs (San Mateo, Santa Clara, New York), so the typical worker earns almost three times what the typical county pays. Healthcare is spread across nearly every county, so the two measures are close. Part of every gap also comes from comparing a mean with a median, so concentration doesn't explain all of it.

**Verification against official BLS totals** (US000 row, private ownership `own_code` 5, `agglvl_code` 14; created by `prepare_assets.py` and saved to `data/processed/task3_verification.csv`):

| Sector | Our county sum | BLS US000 | Difference | Employment covered | Payroll covered |
| --- | --- | --- | --- | --- | --- |
| Information | $3,394 | $3,355 | +1.2% | 87.2% | 88.2% |
| Manufacturing | $1,631 | $1,643 | −0.8% | 98.1% | 97.4% |
| Retail Trade | $799 | $809 | −1.2% | 98.7% | 97.5% |
| Healthcare | $1,250 | $1,243 | +0.6% | 94.9% | 95.5% |
| Accommodation & Food | $574 | $574 | 0.0% | 97.9% | 97.9% |

**Why the small differences?** Counties BLS suppresses for confidentiality (disclosure code "N"), statewide "unassigned" (999) rows and territories are included in the national US000 total but not in our cleaned county file. Information has the lowest coverage (87%), meaning more tech jobs sit in suppressed or unassigned records, but it still matches within 1.2%. This confirms our method.

---

## 8. Task 4: The Dash app, tab by tab

Every chart has a title and subtitle, axis labels with units, colorblind-safe colors (the Okabe–Ito palette), the caption "Source: U.S. Bureau of Labor Statistics," at least one Dash control, and a "What this shows" insight box.

**10 distinct chart types:** indexed line, grouped bar, violin + box, range plot, bubble scatter, calendar heatmap, choropleth map, histogram + marginal box, slopegraph, treemap.

### Tab 1: Introduction
Loads `docs/intro_and_research_questions.md` (context, central question, RQs, hypotheses, data, limitations) and explains how to use the app.

### Tab 2: Data & Cleaning
Data sources (including where the metro file came from), the 7 cleaning steps (read from `cleaning_log.csv`) and the engineered features table.

### Tab 3: Wages vs. Inflation (RQ1)

| Chart | Type and controls | How the code works | What it shows |
| --- | --- | --- | --- |
| **1** | Indexed multi-series line. Series multi-select, nominal/real toggle, date-range slider | Each series = 100 × value ÷ first value in the selected window, so dollars and index points share one axis. Real view uses the `*_real` columns. COVID and Oct 2025 bands are shaded. | Jan 2019–Dec 2025: CPI +29%, shelter +35%, food +34%, energy +40%. Pay: Accommodation & Food +44%, Retail +35%, all private +34%, Manufacturing +32%, Healthcare +31%, **Information +29%**. Real: Information about 4.5% below 2019 by mid-2022; Accommodation & Food +11.5% by Dec 2025. April 2020 spike = composition effect (low-paid workers lost jobs). |
| **2** | Grouped bar. Measure checklist, year slider | Sums the 12 monthly JOLTS values per year (full years only), shown in millions | Hires and quits peaked in **2022** (77M / 51M). Layoffs spiked only in **2020** (41M vs. 22M in 2019). By 2025 hires (63M) and quits (38M) were below 2019, a "low-hire, low-fire" market. Quits per layoff: 3.4 (Apr 2022) → about 1.9 (Dec 2025). |
| **6** | Calendar heatmap. Metric dropdown, level / month-over-month | Pivot year × month (1–12); month-over-month with `fill_method=None`; color capped so 2020 doesn't wash out other months; gap cells outlined | Unemployment 3.5% (Feb 2020) → **14.8% (Apr 2020)**; below 4% by early 2022; up to 4.5% by Nov 2025. Oct 2025 is a grey "No data" cell, and November's change shows "n/a." |
| **9** | Slopegraph. Wages / real wages / prices; two year dropdowns | Annual means (missing months skipped); labels pushed apart so none overlap | 2019 → 2025: prices about +26%; Accommodation & Food wages about +39%; Information about +25%. The lowest-paid sector gained the most. |

### Tab 4: Geography & Concentration (RQ2, RQ3, Task 3)
Starts with the Task 3 tables (Section 7), then:

| Chart | Type and controls | What it shows |
| --- | --- | --- |
| **3** | Violin + box, plus a black diamond for the weighted average. View dropdown (focused / include outliers / exclude flagged outliers) | Information has the widest spread (max $12,867, San Mateo CA), and its diamond sits far above most counties. Accommodation & Food has the lowest median ($412) with an $8,024 outlier (Montgomery County IL). Healthcare is nearly symmetric; Retail has the narrowest spread. |
| **7** | County choropleth. Sector dropdown | Tech and manufacturing pay cluster in a few hubs (Santa Clara and San Mateo lead). Healthcare and Retail are more even. Read single-county extremes with care (Cottle County TX retail: 43 workers). The color scale differs by sector. |
| **8** | Histogram + marginal box for CA, TX, NY, OH. Sector dropdown | California has the highest median in 4 of 5 sectors (Information $1,496, Healthcare $1,160, Retail $804, Accommodation & Food $580). New York leads Manufacturing ($1,455). County-level and not cost-of-living adjusted. |
| **10** | Treemap, our own chart (state → county). Sector dropdown, click to drill down | California holds 11.8% of the five sectors' jobs, Texas 8.3%, New York 6.2%, Florida 6.1%. For Information, CA + NY + TX hold **38%** of jobs, which explains its large Task 3 gap. |

*Technical note:* Donzelle's charts were built with Plotly's own in-figure dropdown menus. `app.py` converts these into **Dash dropdowns** (`apply_menu_choice`), applies the colorblind-safe palette and adds the weighted-average marker.

### Tab 5: Occupations (RQ4)

| Chart | Type and controls | What it shows |
| --- | --- | --- |
| **4** | Range plot: 10th percentile (dot) → median (tick) → 90th percentile (diamond). SOC family dropdown (15 Computer & Math, 29 Healthcare Practitioners, 51 Production, 41 Sales, 35 Food), number-of-jobs slider | Widest gaps: securities/financial sales agents **$168,130**, computer & information research scientists $151,450, veterinarians $142,540. Medians hide how different two careers in the same job can be. Top-coded jobs are excluded. |
| **5** | Bubble scatter: location quotient vs. median pay, size = employment. Occupation dropdown, employment-floor slider (100–2,500, default 1,000) | Across 461 occupations the average correlation ≈ **−0.05**, so concentration doesn't reliably raise pay. Software developers +0.60 and data scientists +0.50; pharmacy technicians −0.60. Correlation is not causation. |

### Tab 6: Prediction (Task 5)
Inputs (sector, state, workers per establishment, county-sector employment) → predicted weekly wage, compared with the sector median. See Section 9.

---

## 9. Task 5: Predictive model

| Item | Details |
| --- | --- |
| **Problem** | Regression: predict a county-sector's average weekly wage (`annual_avg_wkly_wage`), QCEW 2024 |
| **Features** | `industry_label`, `state_fips`, `workers_per_estab`, `annual_avg_emplvl` |
| **Data** | 12,175 rows, 3,097 counties, 51 state categories (50 states + DC) |
| **Split** | **County-grouped** train/test split (9,799 / 2,376), so the same county never appears in both sets. Seed 42. |
| **Pipeline** | One-hot encoding for categories and scaling for numbers, inside a scikit-learn pipeline |
| **Leakage avoided** | `total_annual_wages` and `avg_annual_pay` are **excluded**, because both are calculated from the target |

| Model | RMSE | MAE | R² |
| --- | --- | --- | --- |
| Ridge Regression | $373.87 | $197.69 | 0.506 |
| Random Forest | $315.73 | $165.10 | 0.648 |
| **Gradient Boosting (selected)** | **$295.71** | **$158.07** | **0.691** |

**Why Gradient Boosting:** lowest RMSE and MAE and highest R², with about 21% lower RMSE than Ridge. Tree models capture non-linear effects such as state × sector interactions. *Honest caveat:* Gradient Boosting was added after the first comparison, so the test scores are comparative rather than a fully independent validation.

**Live example:** Manufacturing, Michigan, 50 workers per establishment, 10,000 employees → **about $1,431/week**, compared with the sector median of $1,212 (+18%).

**Limitations:** predictions are county-sector averages, not individual salaries; the data is observational, so effects aren't causal; inputs far outside the training range are less reliable. The saved model needs **scikit-learn 1.6.1** (pinned in `requirements.txt`).

---

## 10. Deployment on Google Cloud

| Piece | Role |
| --- | --- |
| `Dockerfile` | Python 3.11 container: installs pinned packages, copies the project, runs `gunicorn app:server` on Cloud Run's `$PORT` |
| `.dockerignore` | Leaves out notebooks and large unused raw files to keep the container small |
| `requirements.txt` | Dash 2.18.2, Plotly 5.24.1, pandas 2.2.2, NumPy 2.0.2, scikit-learn 1.6.1, geopandas 1.0.1, gunicorn |
| `data/geo/counties_2024_20m.geojson` | County shapes stored in the repo, so the app doesn't download a shapefile at start-up |
| **Google Cloud Run** | Hosts the container and provides the public HTTPS URL; scales to zero when idle |
| **Billing** | Google Cloud education coupon applied to a personal Gmail account (project `dse6000-group5`) |

**Deploy or update** (in Cloud Shell):
```bash
cd ~/dse-6000-group5-project && git pull
gcloud run deploy group5-labor-dash --source . --region us-central1 \
  --allow-unauthenticated --memory 2Gi --cpu 1 --timeout 300
```
`--source .` makes Cloud Build build the image from the `Dockerfile`; Artifact Registry stores it; Cloud Run serves it. The first load after a quiet period takes 20–40 seconds while the app starts.

---

## 11. How to run and reproduce

```bash
# 1. Download raw data (no API key needed)
python fetch_bls_data.py

# 2. Clean data: run notebooks/data_cleaning_final.ipynb  -> data/processed/

# 3. County boundaries + Task 3 verification (one time)
python prepare_assets.py

# 4. Run the app locally
pip install -r requirements.txt
python app.py            # http://localhost:8080
```

---

## 12. Key findings and limitations

**Key findings**
1. **Inflation hit sectors differently.** From 2019 to 2025, lower-paid Accommodation & Food workers gained the most purchasing power, while Information, the best-paid sector, only kept pace with overall prices and fell behind shelter and food.
2. **Labor-market tightness explains the timing.** Quits peaked in 2022, when workers switched jobs for raises; by 2025 the market was "low-hire, low-fire."
3. **Averages hide concentration.** Information's typical worker earns 174% more than its typical county, because 76% of its jobs are in 5% of counties.
4. **Our method checks out.** County-summed weighted wages match official BLS national totals within ±1.2%.
5. **Concentration ≠ higher pay** for most occupations (correlation ≈ −0.05), with tech jobs the main exception.
6. **County pay is fairly predictable** from sector, state and workplace size (Gradient Boosting R² 0.69).

**Limitations**
- The time series is national only (no monthly sector data by county).
- October 2025 CPI and unemployment are missing.
- Suppressed counties and top-coded wages are underrepresented.
- Wages aren't adjusted for local cost of living.
- QCEW sectors (NAICS) and OEWS occupations (SOC) don't map perfectly.
- All findings are descriptive or associational, not causal.

---

## 13. Rubric coverage

| Rubric item | Points | Where it's covered |
| --- | --- | --- |
| Introduction & Research Questions | 3 | Introduction tab; `docs/intro_and_research_questions.md`; Section 3 |
| Data Cleaning & Preparation | 5 | 7 steps in the cleaning notebook, `cleaning_log.csv`, Data & Cleaning tab; Oct 2025, OEWS suppression, o_group/FIPS, reshaping/features |
| Visualizations (10+ distinct types) | 10 | 10 chart types, all with Dash controls, labels with units, colorblind-safe colors, BLS captions, no overlapping text |
| Written Insights & Narrative | 2 | "What this shows" box on every chart; Task 3 interpretation and verification |
| Model Building | 5 | 3 models with test metrics, justified winner, live Prediction tab |
| Video | −2 if missing | Section 15 script; every member presents |
| Deployed app + zip | Required | Google Cloud Run URL; GitHub **Code → Download ZIP** |

---

## 14. Glossary

| Term | Meaning |
| --- | --- |
| BLS | U.S. Bureau of Labor Statistics |
| CPI-U | Consumer Price Index for All Urban Consumers (inflation) |
| CES | Current Employment Statistics: payroll jobs and hourly earnings |
| CPS | Current Population Survey: the unemployment rate |
| JOLTS | Job Openings and Labor Turnover Survey: openings, hires, quits, layoffs |
| QCEW | Quarterly Census of Employment and Wages: county jobs and wages |
| OEWS | Occupational Employment and Wage Statistics: wage percentiles by job |
| NAICS / SOC | Industry codes / occupation codes |
| FIPS | 5-digit state + county code (e.g. `01001`) |
| MSA | Metropolitan Statistical Area |
| Location quotient | Local job share ÷ U.S. job share (above 1 = more concentrated) |
| Top-coding | BLS hides wages above a ceiling (shown as blank) |
| Composition effect | An average changes because *who* is counted changes, not individual pay |
| Cloud Run | Google's service for running containerized web apps |

---

## 15. Video script

**Format:** Microsoft Teams recording, about 14:30 (limit 15:00). Each person presents **everything they built in one turn** and shares their own screen. **SHOW** = what to put on screen; the quoted text = what to say (speak naturally; keep the numbers accurate).

| # | Presenter | Content | Time |
| --- | --- | --- | --- |
| 1 | Akshay Dalvi | Introduction, data and pipeline, Charts 1, 2, 9, deployment | ~5:00 |
| 2 | Akriti Mahto | Data cleaning (7 steps), Chart 6 | ~3:00 |
| 3 | Donzelle Collins | Task 3 + BLS check, Charts 3, 7, 8, 10 | ~3:15 |
| 4 | Nikhil Pillai | Charts 4, 5, model, live prediction, closing | ~3:15 |

### 1. Akshay Dalvi (~5:00)

**SHOW:** the app header and Introduction tab.

> Hi, we are Group 5: Akshay Dalvi, Akriti Mahto, Donzelle Collins and Nikhil Pillai. Our project is called "Same Sector, Different Paycheck." We asked one question: is a well-paying sector well-paying everywhere and for everyone, or do location and occupation decide what workers actually earn?
>
> We chose the Industry Spotlight lens and blended in geography. We compare five sectors (Information, Manufacturing, Healthcare and Social Assistance, Retail Trade, and Accommodation and Food Services) over time, across counties and metro areas, and across occupations. Our five research questions cover paychecks versus prices, the geography of pay, typical county versus typical worker, career pay ranges, and predicting county wages.

**SHOW:** GitHub, `fetch_bls_data.py` (the 5 `AHE_` lines in `SERIES_MAP`), then the folder list.

> For data, we used four BLS datasets. I extended the starter script, fetch_bls_data.py, by adding five sector average-hourly-earnings series, so the time series matches our sectors: 17 monthly series from 2015 to 2025. We also used 2024 county data from QCEW and May 2024 occupation wages from OEWS, including the official metro workbook.
>
> Here is how the project is built. The starter script downloads raw data. Akriti's cleaning notebook writes cleaned files to data/processed. Each team member wrote a chart module (mine is charts_timeseries.py), and app.py imports all of them and adds the Dash controls, captions and insights. We collaborated through one GitHub repository using Google Colab.

**SHOW:** the Wages vs. Inflation tab, Chart 1 (nominal), plus a quick look at `chart1_indexed_lines`.

> Chart 1 answers our first question: are paychecks keeping up with prices? Wages are in dollars and prices are index points, so in the code every series is divided by its first value in the selected window and multiplied by 100. That puts everything on one axis, starting at 100. From January 2019 to December 2025, overall prices rose 29 percent, while shelter and food rose about 35 percent. Accommodation and Food pay rose 44 percent, the most, while Information, the highest-paid sector, rose only 29 percent.

**SHOW:** switch to Real wages and point at the grey October 2025 band.

> Switching to real wages removes inflation, using December-2025 dollars. Information workers fell about four and a half percent below their 2019 purchasing power by mid-2022, while Accommodation and Food stayed above it. The jump in April 2020 is a composition effect: millions of lower-paid workers lost their jobs, which raised the average. The grey band is October 2025, when CPI wasn't collected. We left it blank instead of filling it.

**SHOW:** Chart 2, moving the year slider.

> Chart 2 adds up the monthly JOLTS numbers for each year. Layoffs spiked only in 2020. Hires and quits peaked in 2022, when workers changed jobs for higher pay. That's the same period when low-wage sectors gained most against inflation. By 2025, hires and quits were below 2019 levels: a low-hire, low-fire market, with fewer than two quits per layoff.

**SHOW:** Chart 9 with 2019 vs. 2025, switching between Wages and Prices.

> Chart 9 is a slopegraph comparing annual averages for any two years. The labels are spaced in the code so they never overlap. Between 2019 and 2025, the lowest-paid sector gained the most, and the highest-paid sector only kept pace with prices.

**SHOW:** the `Dockerfile`, then the Cloud Run page, then the live URL.

> Finally, deployment. This Dockerfile builds a Python container, installs our pinned package versions, including the scikit-learn version the model was trained with, and starts the app with gunicorn. We deployed it on Google Cloud Run with one gcloud command from Cloud Shell, using our course coupon, which gives us this public URL. Now Akriti will explain how we cleaned the data.

### 2. Akriti Mahto (~3:00)

**SHOW:** the Data & Cleaning tab.

> Thanks, Akshay. Behind every chart you just saw is the cleaning work in notebooks/data_cleaning_final.ipynb. We documented seven steps, and they're listed here in the app.

**SHOW:** the notebook cells for the October 2025 check and `pct_change(fill_method=None)`.

> First, missing values. In October 2025, five CPI series and the unemployment rate are blank because of the 2025 lapse in appropriations; the footnotes column says so. We decided not to fill them, because any value would be invented. We used pct_change with fill_method equals None so pandas doesn't silently forward-fill, and the charts label the gap.
>
> Second, OEWS suppression. Hourly wages are blank for jobs without a standard 2,080-hour schedule, like teachers, and very high wages are top-coded. So we used the annual wage columns and added flags instead of filling values.

**SHOW:** the cells for FIPS as text, the 999 regex, the territory filter and the `o_group` split.

> Third, FIPS codes. We loaded area_fips as text to keep leading zeros, and removed 233 unassigned rows ending in 999 and 345 Puerto Rico and Virgin Islands rows, leaving 15,318 county-industry rows. Fourth, the o_group column mixes totals, major groups and detailed jobs. Summing everything overstates employment four times, so every chart uses one level.
>
> Fifth, small-area outliers: a tiny metro can have a location quotient above 300, so we tested employment cutoffs and flagged extreme county values instead of deleting them. Sixth, mixed units: we never plot dollars, percents and index points on one raw axis. Seventh, we cleaned labels and dates and engineered features: real wage, quits-to-layoffs, workers per establishment, spread ratio, pay skew and metro pay premium, shown in this feature table.

**SHOW:** Chart 6 with Unemployment (level), then Layoffs (month-over-month), plus a quick look at `charts_calendermatrix.py`.

> My chart is Chart 6, a calendar heatmap. Each row is a year and each column a month, sorted numerically from January to December. You can see the shock: unemployment jumped from 3.5 percent in February 2020 to 14.8 percent in April. It fell below 4 percent by early 2022 and crept up to 4.5 percent by November 2025. The grey cell is October 2025, which wasn't collected, and November's change shows n/a because it would need October. Now Donzelle will cover geography and Task 3.

### 3. Donzelle Collins (~3:15)

**SHOW:** the Geography & Concentration tab, the Task 3 table, then `calculate_task3` in `charts_qcew.py`.

> Thanks, Akriti. Task 3 compares the typical county with the typical worker. The unweighted median gives every county one vote. The employment-weighted average adds up total payroll and divides by 52 times total employment, so big counties count in proportion to their workers. This is calculated in calculate_task3 in my module, charts_qcew.py.
>
> Information shows by far the largest gap: the median county pays $1,238 a week, but the typical Information worker earns $3,394, which is 174 percent more. That's because the top five percent of counties hold 76 percent of its jobs. Healthcare has the smallest gap, 21 percent, because hospitals and clinics are in almost every county.

**SHOW:** the verification table.

> We verified our numbers against the official BLS national totals. All five sectors are within about 1.2 percent. The small differences happen because suppressed counties and statewide unassigned rows are in the national total but not in our county file. Information has the lowest coverage, 87 percent, and still matches.

**SHOW:** Chart 3, switching to Include Outliers.

> Chart 3 shows the full county distribution as violins with box plots, and the black diamond is the weighted average. Information's diamond sits far above most counties. That's the concentration a single average hides. Accommodation and Food has the lowest median, $412, but one outlier county at over $8,000.

**SHOW:** Chart 7 with Information, then Healthcare.

> Chart 7 maps county wages. Tech pay clusters in a few hubs like Santa Clara and San Mateo in California, while Healthcare is spread more evenly. Extreme single counties need care: one Texas county tops Retail with only 43 workers.

**SHOW:** Chart 8, switching sectors.

> Chart 8 compares California, Texas, New York and Ohio. California has the highest median county wage in four of five sectors, and New York leads Manufacturing.

**SHOW:** Chart 10, clicking California to drill down.

> Chart 10, our own chart, is a treemap of where workers are. California, New York and Texas hold 38 percent of Information jobs, which explains the big Task 3 gap. Now Nikhil will cover occupations and our prediction model.

### 4. Nikhil Pillai (~3:15)

**SHOW:** the Occupations tab, Chart 4, switching SOC family, plus a quick look at `charts_oews.py`.

> Thanks, Donzelle. Chart 4 is a range plot from the 10th to the 90th percentile of annual pay, with the median marked. Securities and financial sales agents have a gap of about $168,000, and computer research scientists about $151,000. Two people in the same job can earn very different amounts, which a median alone hides. Jobs top-coded by BLS are excluded.

**SHOW:** Chart 5 with Software Developers, then Pharmacy Technicians, moving the employment floor.

> Chart 5 asks whether metros where a job is concentrated pay more. The x-axis is the location quotient and bubble size is employment, with an employment floor to remove tiny-metro noise. Across 461 occupations the average correlation is about zero, minus 0.05. Software developers do earn more where they cluster, plus 0.6, but pharmacy technicians earn less.

**SHOW:** the Prediction tab, the model comparison table, then `model/predict.py` briefly.

> For Task 5 we predict a county's average weekly wage from industry, state, workers per establishment and employment. We used a county-grouped train/test split, so no county appears in both, and a pipeline with one-hot encoding and scaling. We excluded wage-derived columns to avoid leakage. Gradient Boosting won with an R-squared of 0.69 and an RMSE of $296, compared with 0.65 for Random Forest and 0.51 for Ridge.

**SHOW:** enter Manufacturing, Michigan, 50 workers per establishment, 10,000 employees.

> Here's a live prediction: a Manufacturing county in Michigan with 50 workers per establishment and 10,000 employees is predicted to pay about $1,431 a week, 18 percent above the sector median.
>
> To wrap up: a sector's national average hides big differences by place and occupation. Lower-paid workers gained the most against inflation, tech pay is concentrated in a few hubs, and our weighted calculations match official BLS totals within about one percent. Thank you for watching.

---

## 16. Recording and submission checklist

**Before recording**
- [ ] Team names in the app header are correct (`TEAM` line in `app.py`, then redeploy)
- [ ] Open the live app 1–2 minutes early (first load is slow)
- [ ] Each presenter has the app and their own code file open in browser tabs
- [ ] Browser zoom at 110–125% so text is readable
- [ ] One timed practice run (aim for under 14:30); check numbers against the live app

**Recording**
- [ ] Microsoft Teams meeting → **Record**; hand over screen sharing at each "Now … will …" line
- [ ] Upload the recording and set sharing so the instructor can view it

**Submit on Canvas (due Tuesday 11:59 pm)**
- [ ] Video URL
- [ ] Deployed app URL (Google Cloud Run)
- [ ] Zip file of the project (GitHub → **Code → Download ZIP**)

---

*Source: U.S. Bureau of Labor Statistics (CPI, CES, CPS, JOLTS, QCEW, OEWS); U.S. Census Bureau county boundaries.*
