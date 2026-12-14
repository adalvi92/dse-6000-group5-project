
from pathlib import Path
import joblib
import pandas as pd
import math

MODEL_DIR = Path(__file__).resolve().parent

model = joblib.load(MODEL_DIR / "model.joblib")

sector_medians = pd.read_csv(
    MODEL_DIR / "sector_medians.csv"
).set_index("industry_label")["median_weekly_wage"]


def predict_weekly_wage(
    industry,
    state_fips,
    workers_per_estab,
    annual_avg_emplvl
):
    """Predict county-level average weekly wages."""

    if industry not in sector_medians.index:
        raise ValueError("Invalid industry selected.")

    state_fips = str(state_fips).zfill(2)

    encoder = model.named_steps[
        "preprocessor"
    ].named_transformers_["categorical"]

    if state_fips not in encoder.categories_[1]:
        raise ValueError("Invalid state selected.")

    workers_per_estab = float(workers_per_estab)
    annual_avg_emplvl = float(annual_avg_emplvl)

    if (
        not math.isfinite(workers_per_estab)
        or not math.isfinite(annual_avg_emplvl)
        or workers_per_estab <= 0
        or annual_avg_emplvl <= 0
    ):
        raise ValueError(
            "Employment inputs must be positive finite numbers."
        )

    input_data = pd.DataFrame([{
        "industry_label": industry,
        "state_fips": state_fips,
        "workers_per_estab": workers_per_estab,
        "annual_avg_emplvl": annual_avg_emplvl
    }])

    prediction = float(model.predict(input_data)[0])
    median = float(sector_medians.loc[industry])
    difference = prediction - median

    return {
        "predicted_wage": round(prediction, 2),
        "sector_median": round(median, 2),
        "difference": round(difference, 2),
        "percentage_difference": round(
            difference / median * 100, 2
        )
    }
