# Same Sector, Different Paycheck: Industry and Geography in the U.S. Labor Market (2015–2025)

*DSE 6000 – Group 5 Final Project · Lens: Industry Spotlight, with geography blended in*

## Introduction

When people talk about "good jobs" and "bad jobs," they usually talk in terms of industries: tech pays well, restaurants don't, manufacturing is in decline, healthcare keeps growing. But an industry's national average can hide a lot. A hospital nurse in rural Ohio and one in San Francisco work in the same sector. So do a cashier in a resort town and one in a small farming county. Where a job is located can matter as much as what the job is.

This project looks at five sectors that cover very different parts of the U.S. economy:

- **Information/Tech/Media**: high pay, concentrated in a few hubs
- **Healthcare & Social Assistance**: present in almost every community
- **Manufacturing**: tied to industrial and rural regions
- **Retail Trade**: low pay and found everywhere
- **Accommodation & Food Services**: the lowest-paid of the five, and the most exposed to economic shocks

We combine four Bureau of Labor Statistics (BLS) datasets to follow these sectors from three angles:

1. **Over time:** monthly national data from 2015 to 2025, covering the 2020 pandemic shock, the 2021–2023 inflation surge, and the 2025 government shutdown.
2. **Across places:** 2024 county-level employment and wages, plus May 2024 metro and nonmetro area wages.
3. **Across occupations:** May 2024 wage percentiles for the jobs that make up each sector.

Our central question is: **Is a well-paying sector well-paying everywhere and for everyone, or do location and occupation shape what workers actually earn?**

## Research Questions

**RQ1 – Paychecks vs. prices (time)**
Between January 2019 and December 2025, did average hourly earnings in each of the five sectors grow faster or slower than consumer prices (overall, shelter, and food)? When did real wages fall behind or catch up during the 2021–2023 inflation surge, and how does that timing line up with how tight the labor market was (job openings and quits)?
*Datasets: BLS time series (sector hourly earnings, CPI, JOLTS)*

**RQ2 – The geography of pay (place)**
Within each sector, where are the highest- and lowest-paying counties? How do selected states (California, Texas, New York, Ohio) compare? Is the pay ranking of sectors the same everywhere, or does it change by location?
*Datasets: QCEW county wages*

**RQ3 – Typical county vs. typical worker (concentration)**
For each sector, how large is the gap between the median county's average pay (unweighted) and the average pay of the typical worker (employment-weighted)? Which sectors are most concentrated in high-wage places?
*Datasets: QCEW county wages and employment*

**RQ4 – Career ladders and the metro premium (occupation)**
Which occupation groups tied to our sectors offer the most room to grow in pay, comparing entry-level (10th percentile) to top (90th percentile) wages? Do metro areas where these occupations are concentrated pay more than the national median, and how do nonmetro areas compare?
*Datasets: OEWS national and OEWS metro/nonmetro*

Occupation groups: Computer & Mathematical (15-), Healthcare Practitioners (29-), Production (51-), Sales (41-), Food Preparation & Serving (35-).

**RQ5 – Predicting county pay (modeling)**
How well can a county's average weekly wage be predicted from its sector, its state, and the size of its workplaces (workers per establishment)? Which of these factors matters most?
*Datasets: QCEW county data (Task 5 machine learning model)*

## Hypotheses (to test, not conclusions)

- **H1:** Sectors with the fastest wage growth during 2021–2023 (likely Accommodation & Food) gained the most against inflation, while higher-paid sectors lost ground in real terms.
- **H2:** Information/Tech will show the largest weighted-vs-unweighted gap, because its workers are concentrated in a few high-wage counties. Retail and Healthcare will show the smallest.
- **H3:** Metro areas pay a premium for the same occupation, and that premium is largest for Computer & Mathematical jobs.
- **H4:** Sector and state together will explain most of the variation in county wages, with workplace size adding some extra predictive power.

## Data Sources

| Dataset | Coverage | Used for |
| --- | --- | --- |
| BLS time series (CPI, CES, CPS, JOLTS) – 17 monthly series | U.S., January 2015 to December 2025 | RQ1 |
| QCEW county employment and wages | All U.S. counties, 2024 annual, 5 sectors plus total | RQ2, RQ3, RQ5 |
| OEWS national occupational wages | U.S., May 2024 | RQ4 |
| OEWS metro and nonmetro occupational wages | Metro areas and nonmetropolitan areas, May 2024 | RQ4 |

## Scope and Limitations

- **The time series are national only.** BLS does not publish monthly sector earnings by county, so the time series set the national context for the geographic analysis.
- **October 2025 is missing** for the CPI and Unemployment Rate series because data collection stopped during the 2025 federal government shutdown. Task 2 explains how we handle this gap.
- **Some county and occupation values are hidden.** BLS suppresses some QCEW county figures for confidentiality and caps the highest OEWS wages (top-coding), so very small counties and the highest wages are underrepresented.
- **The datasets don't line up perfectly.** QCEW sectors (NAICS industry codes) and OEWS occupation groups (SOC codes) measure different things, so connecting an occupation to a sector is an approximation.
