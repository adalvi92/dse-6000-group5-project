
# Member 4 - Occupations and Predictive Modeling

Author: Nikhil Pillai

## Chart 4 - Occupational Wage Ranges

Source: BLS OEWS, May 2024, National Data.

The chart compares annual wages from the 10th to
90th percentile across detailed occupations.

- SOC family dropdown and Top N control.
- Occupations ranked by absolute wage spread.
- 210 eligible occupations across five SOC families.
- Suppressed, top-coded, unreliable and invalid
  wage observations excluded from the analysis.

### Key Insight

Securities, commodities, and financial services
sales agents exhibit a wage spread of $168,130.
Computer and information research scientists show
a spread of $151,450, while veterinarians show
a spread of $142,540.

These differences highlight substantial within-
occupation wage variation that median wages alone
cannot capture.

## Chart 5 - Metropolitan Specialization and Wages

Source: BLS OEWS, May 2024, Metropolitan Data.

The chart examines the relationship between
occupational location quotient and annual median
wages across metropolitan areas.

- X-axis: Location quotient.
- Y-axis: Annual median wage.
- Bubble size: Occupational employment.
- Reference line: Location quotient of 1.
- Controls: Occupation and minimum employment.

### Data Correction

The original geographic dataset contained
nonmetropolitan observations (area_type = 6).

The correct metropolitan workbook was extracted
from the official BLS archive:

https://www.bls.gov/oes/special-requests/oesm24ma.zip

Workbook: MSA_M2024_dl.xlsx

- Original observations: 150,176.
- Valid cleaned observations: 135,836.
- Metropolitan areas: 393.
- Detailed occupations: 814.
- Metropolitan area_type: 4.
- Duplicate area-occupation records: 0.

### Key Insight

Across 461 occupations with at least 10 metropolitan
observations and a minimum employment of 500,
the average Pearson correlation was -0.046.

Software developers showed a positive correlation
of approximately 0.596, while data scientists
showed a correlation of approximately 0.496.
Pharmacy technicians showed a negative correlation
of approximately -0.600.

Occupational specialization does not consistently
translate into higher wages. These associations
should not be interpreted as causal relationships.

## Task 5 - Predictive Modeling

Source: BLS QCEW, 2024 annual county-level data.

Target: annual_avg_wkly_wage

Features:
- industry_label
- state_fips
- workers_per_estab
- annual_avg_emplvl

### Methodology

- 12,175 observations across five industry sectors.
- 3,097 counties and 51 state-level categories.
- County-grouped train/test split.
- Training observations: 9,799.
- Testing observations: 2,376.
- One-hot encoding of categorical variables.
- Standardization of numerical variables.
- Random seed: 42.
- Target-derived wage variables excluded.
- Flagged outliers retained.

### Model Comparison

| Model | RMSE | MAE | R2 |
|---|---:|---:|---:|
| Ridge Regression | 373.8730 | 197.6898 | 0.5059 |
| Random Forest | 315.7316 | 165.1004 | 0.6476 |
| Gradient Boosting | 295.7109 | 158.0740 | 0.6909 |

### Selected Model

Gradient Boosting achieved the lowest RMSE and
MAE and the highest R2.

It explained approximately 69.09% of wage variation
in the test dataset and reduced RMSE by approximately
20.91% compared with Ridge Regression.

Gradient Boosting was added after reviewing the
initial model results. Therefore, these test scores
are comparative estimates rather than independent
post-selection validation.

### Limitations

Predictions are county-sector estimates, not
individual employee salary predictions.

The model uses observational data and does not
establish causal relationships.

Predictions outside the training data distribution
should be interpreted cautiously.

## Dashboard Integration

### Chart 4

Load:
data/processed/oews_wage_range.csv

Import:
from charts_oews import chart4_wage_range

Function:
chart4_wage_range(df, soc_family="15", top_n=10)

### Chart 5

Load:
data/processed/oews_metro_scatter.csv

Import:
from charts_oews import chart5_metro_scatter

Function:
chart5_metro_scatter(
    df, occupation="Data Scientists",
    min_employment=500
)

### Live Prediction

Import:
from model.predict import predict_weekly_wage

Example:
predict_weekly_wage("Manufacturing", "26", 50, 10000)

Expected results:
- Predicted weekly wage: $1,430.88
- Sector median: $1,212.00
- Difference: +$218.88
- Percentage difference: +18.06%

The example uses illustrative inputs.

Sector medians are descriptive benchmarks calculated
from the complete cleaned modeling dataset.

### Model Artifacts

- model/model.joblib
- model/model_comparison.csv
- model/sector_medians.csv
- model/predict.py

The saved pipeline was reloaded and verified.
Prediction functionality was tested across all
five industry sectors.

Final Dash integration and deployment testing
remain pending.


## Prediction Tab Integration

Import from model.prediction_tab:
- make_prediction_layout
- register_prediction_callbacks

Use make_prediction_layout() as the Prediction tab
content and call register_prediction_callbacks(app)
once during application initialization.

Recommended Chart 5 initial employment floor: 1000,
consistent with the team plan.

## Tested Package Versions

- scikit-learn: 1.6.1
- Plotly: 5.24.1
- Dash: 2.18.2

The saved model was trained using scikit-learn 1.6.1.

## Integration Testing Results

- Chart 4: All five SOC families generated successfully.
- Chart 5: Three occupations tested successfully.
- Both charts generated directly from saved CSV files.
- Dash layout and dependency endpoints returned HTTP 200.
- Prediction callback returned correct wage estimates.
- Industry changes generated updated predictions.
- Invalid numerical inputs were rejected.

Server-side functionality verified successfully.
Browser rendering in Colab was unsuccessful.
Final visual testing remains pending in the deployed app.
