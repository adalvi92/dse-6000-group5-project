"""
'Data & Cleaning' tab for the Group 5 Dash app.

Contents:
  - Tab text: data sources, the 7 cleaning steps, engineered features, limitations
  - Cleaning log table (read from data/clean/cleaning_log.csv)
  - Feature dictionary table (data/clean/feature_dictionary.csv)
  - Chart 6: calendar heatmap (year x month) with the Oct 2025 gap marked

Use it in app.py:
    from data_cleaning_tab import layout as cleaning_layout
    dcc.Tab(label="Data & Cleaning", children=cleaning_layout)

Or run this file by itself to preview the tab:
    python data_cleaning_tab.py
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, Input, Output, callback


# ---------------------------------------------------------------- load data
def find_clean_dir():
    """Look for data/processed next to this file, one folder up, or in the current folder."""
    here = Path(__file__).resolve().parent
    for folder in [Path.cwd(), here, here.parent]:
        if (folder / "data" / "processed").exists():
            return folder / "data" / "processed"
    raise FileNotFoundError("Could not find data/processed - run notebooks/data_cleaning.ipynb first.")


CLEAN_DIR = find_clean_dir()

ts = pd.read_csv(CLEAN_DIR / "timeseries_clean.csv", parse_dates=["date"])
features = pd.read_csv(CLEAN_DIR / "timeseries_wide_features.csv", parse_dates=["date"])
cleaning_log = pd.read_csv(CLEAN_DIR / "cleaning_log.csv")
feature_dictionary = pd.read_csv(CLEAN_DIR / "feature_dictionary.csv")


# ---------------------------------------------------------------- chart 6
# Chart 6: How do seasonality and shocks (2020, 2025 gap) show up month by month?
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Month-over-month % change for each series. fill_method=None: no forward-filling over the Oct 2025 gap.
ts = ts.sort_values(["series_id", "date"])
ts["mom_pct"] = ts.groupby("series_id")["value"].pct_change(fill_method=None) * 100

# Dropdown label -> (metric, column, color scale, unit, diverging?)
CHART6_OPTIONS = {
    "Unemployment rate (%)": ("Unemployment_Rate_Pct", "value", "Blues", "%", False),
    "CPI change from previous month (MoM %)": ("CPI_All_Items", "mom_pct", "RdBu_r", "%", True),
}
CHART6_DEFAULT = "Unemployment rate (%)"


def calendar_matrix(option):
    """One row per year, one column per month (1..12), plus the cells that are missing."""
    metric, column, _, _, _ = CHART6_OPTIONS[option]

    rows = ts[ts["metric"] == metric]
    data = pd.DataFrame({"date": rows["date"], "level": rows["value"], "shown": rows[column]})
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month            # numeric month = calendar order

    matrix = data.pivot(index="year", columns="month", values="shown")
    matrix = matrix.reindex(columns=range(1, 13))    # always Jan..Dec
    matrix = matrix.dropna(how="all")

    # Missing cells after the first real value (Jan 2015 has no MoM change by definition, so it is not a gap)
    first_valid = data.dropna(subset=["shown"])["date"].min()
    gaps = data[data["shown"].isna() & (data["date"] > first_valid)]

    # "no data" = BLS didn't collect the month; "n/a" = month exists but the change needs the missing month
    gap_cells = []
    for _, row in gaps.iterrows():
        reason = "no data" if pd.isna(row["level"]) else "n/a"
        gap_cells.append((row["year"], row["month"], reason))
    return matrix, gap_cells


def make_calendar_heatmap(option=CHART6_DEFAULT):
    matrix, gap_cells = calendar_matrix(option)
    _, _, colors, unit, diverging = CHART6_OPTIONS[option]
    years = [str(y) for y in matrix.index]
    decimals = 2 if diverging else 1

    # Cell labels and hover text
    labels, hover = [], []
    for year in matrix.index:
        label_row, hover_row = [], []
        for month in range(1, 13):
            value = matrix.loc[year, month]
            if pd.isna(value):
                label_row.append("")
                hover_row.append(f"{MONTHS[month - 1]} {year}: no value")
            else:
                value = round(value, decimals) + 0.0          # + 0.0 turns -0.0 into 0.0
                sign = "+" if diverging and value > 0 else ""
                label_row.append(f"{sign}{value:.{decimals}f}")
                hover_row.append(f"{MONTHS[month - 1]} {year}: {sign}{value:.2f}{unit}")
        labels.append(label_row)
        hover.append(hover_row)

    # Diverging colors for change (0 = white), sequential for levels
    color_args = {}
    if diverging:
        biggest = matrix.abs().max().max()
        color_args = dict(zmid=0, zmin=-biggest, zmax=biggest)

    # Number positions (0, 1, 2...) on both axes; names only in the tick labels.
    # (Text positions like y="2025" are read as the number 2025 and squash the chart.)
    fig = go.Figure(go.Heatmap(
        z=matrix.values, x=list(range(12)), y=list(range(len(years))),
        text=labels, texttemplate="%{text}", textfont=dict(size=10),
        customdata=hover, hovertemplate="%{customdata}<extra></extra>",
        colorscale=colors, xgap=2, ygap=2, colorbar=dict(title=unit),
        **color_args,
    ))

    # Mark every gap cell
    for year, month, reason in gap_cells:
        if year not in matrix.index:
            continue
        x = month - 1
        y = list(matrix.index).index(year)
        fig.add_shape(type="rect", x0=x - 0.5, x1=x + 0.5, y0=y - 0.5, y1=y + 0.5,
                      fillcolor="rgba(120,120,120,0.35)", line=dict(color="black", width=2, dash="dot"))
        label = "No<br>data" if reason == "no data" else "n/a"
        fig.add_annotation(x=x, y=y, text=label, showarrow=False, font=dict(size=9, color="black"))
        hover[y][x] = (f"{MONTHS[x]} {year}: not collected (2025 lapse in appropriations)" if reason == "no data"
                       else f"{MONTHS[x]} {year}: can't compute the change because October 2025 is missing")
    fig.data[0].customdata = hover

    note = ("Gray boxes: Oct 2025 not collected (2025 lapse in appropriations); "
            "Nov 2025 change can't be computed without October" if diverging
            else "Gray box: Oct 2025 not collected (2025 lapse in appropriations), left blank")
    fig.update_xaxes(tickvals=list(range(12)), ticktext=MONTHS, side="top")
    fig.update_yaxes(tickvals=list(range(len(years))), ticktext=years, autorange="reversed")
    fig.update_layout(
        title=dict(text=f"Chart 6 — {option}, month by month<br><sup>{note}</sup>"),
        plot_bgcolor="white", height=560, margin=dict(t=110, l=60, r=20, b=30),
    )
    return fig


# ---------------------------------------------------------------- tab text
INTRO = """
### Where the data comes from

All data comes from the **U.S. Bureau of Labor Statistics (BLS)** and is downloaded by `fetch_bls_data.py`.

| Dataset | What it covers | Rows |
|---|---|---|
| **Time series** (`bls_timeseries.csv`) | 17 monthly series, Jan 2015 – Dec 2025: CPI, hourly earnings, JOLTS, payrolls, unemployment | 2,244 |
| **QCEW county** (`bls_qcew_county.csv`) | 2024 annual employment, establishments and wages for every county in 5 private industries + all industries | 15,896 |
| **OEWS national** (`bls_oews_national.csv`) | May 2024 employment and wages for U.S. occupations | 1,403 |
| **OEWS nonmetro** (`bls_oews_msa.csv`) | May 2024 occupations in 137 **nonmetropolitan** areas | 48,828 |
| **OEWS metro** (`bls_oews_metro.csv`) | May 2024 occupations in 393 **metropolitan** areas | 150,176 |

The raw files have **no duplicate rows**. All cleaned tables are saved in `data/clean/` and used by every tab of this app.
"""

STEPS = [
    ("1. Missing values in October 2025",
     "Five CPI series and the unemployment rate have no value for **October 2025**. BLS footnotes say the data was "
     "not collected during the **2025 lapse in appropriations**. We keep these as **blank (NaN)** rather than "
     "inventing a number. Year-over-year changes use `pct_change(12, fill_method=None)`, so pandas does not quietly "
     "copy September's value into October. Real wages for that month are blank too. Every time chart shades the gap, "
     "and Chart 6 below marks it with a gray box."),
    ("2. Suppressed and top-coded wages",
     "Some OEWS wages are missing for clear reasons: **teachers and pilots** have no hourly wage (they don't work a "
     "standard 2,080-hour year), **actors** have no annual wage, BLS **withholds** some small-area wages (444 rows), "
     "and pay above **$239,200** is **top-coded** (e.g. surgeons). We compare jobs using **annual** wages, add "
     "True/False flags instead of guessing values, and drop missing rows only inside the chart that needs them. "
     "The **metro file** still contained the raw BLS markers (`*` = not available, `**` = employment not released, "
     "`#` = top-coded), so its numbers loaded as text. We turned each marker into a flag (4,121 top-coded rows, "
     "2,975 with employment not released) and then converted the columns to numbers. We also flag rows whose "
     "employment estimate is unreliable (relative error ≥ 30%): 2,731 nonmetro and 7,856 metro."),
    ("3. County codes, non-county rows and territories",
     "County codes are kept as **text** so `01001` (Autauga County, AL) doesn't become `1001`. We remove 233 "
     "**unassigned (`999`)** rows and 345 **Puerto Rico / Virgin Islands** rows, leaving **15,318** rows for the "
     "50 states + DC. The same rule removes the **6 Puerto Rico metros**, leaving **387 metro areas**. "
     "All values are checked to be above zero before dividing or using log scales."),
    ("4. Double counting in job categories",
     "The OEWS tables mix totals, major groups, minor groups, broad groups and single jobs. Adding every row counts "
     "employment **4 times**. Every chart uses **one level only**: single (`detailed`) jobs, or `major` job groups "
     "such as 15- Computer & Math. As a check, metro + nonmetro totals add up to 96.5% of U.S. employment, and "
     "89% of those jobs are in metro areas."),
    ("5. Outliers in small areas",
     "A location quotient compares a job's local share with its national share, so specialised places produce huge values: "
     "**240** for mining in rural West Virginia, and **366** for textile mills in **Dalton, GA** (the carpet capital). "
     "We tested cutoffs of 0, 200, 500 and 1,000 workers and use **500+ workers** with a **log axis** for scatter plots. "
     "The biggest values are real places with thousands of workers, so we label them instead of deleting them. Unusual "
     "county values are **flagged, not deleted**. One value is not believable: Montgomery County, IL reports "
     "**$8,024/week** in Accommodation & Food (typical: $412), so it is marked suspect and left out of wage charts."),
    ("6. Mixed units in the time series",
     "The time series mixes **index points, dollars per hour, percent and thousands of workers**. We never put "
     "different units on one y-axis. To compare them we use **Index = 100 at the start of the chosen time window**, "
     "year-over-year %, or z-scores. To show levels we use separate panels."),
    ("7. Text, dates and new features",
     "Dates are real dates, and months are sorted **Jan → Dec** (not alphabetically). Industry and area names are cleaned "
     "(underscores, \", All Other\"), and long metro names are shortened to the first city plus every state: "
     "\"San Jose-Sunnyvale-Santa Clara, CA\" → \"San Jose, CA\", \"Boston-Cambridge-Newton, MA-NH\" → \"Boston, MA-NH\". "
     "The QCEW file is confirmed to be annual (`qtr = 'A'`). We created six new features, listed in the table below. "
     "**Metro Pay Premium** compares the same job's median pay in a metro with the U.S. median. The same job pays "
     "about **33% more in San Jose** and **31% more in San Francisco**, but about **24% less in Gadsden, AL**."),
]

LIMITS = """
### Limits to keep in mind
- **Metro Pay Premium is a median across jobs:** most of the 387 metros are small, so the typical metro premium is
  slightly negative (about −5%). Nonmetro areas are lower again (about −10%). The premium is blank for top-coded jobs.
- **Areas vs. the nation:** BLS estimates areas separately, so metro + nonmetro employment is 96.5% of the U.S. total, not 100%.
- **Suppressed counties:** BLS hides small counties for confidentiality (e.g. Healthcare appears in only 1,846 counties).
  County sums are slightly below national totals.
- **Unassigned workers:** the 5.5 million workers in `999` rows can't be placed in a county. With them added back,
  our counties match the official BLS total of **155.0 million** workers.
- **Hours not adjusted:** QCEW weekly wages include part-time workers, so part-time-heavy industries look lower-paid.
"""


CHART6_TEXT = """
**How to read it:** each cell is one month. Months run **January → December** (sorted by month number, not
alphabetically), and each row is one year.

- **Seasonality:** BLS publishes these series **seasonally adjusted**, so no month repeats a pattern year after
  year. Read down any column and it doesn't stand out. We tested this: in normal years (2015–19, 2022–25), no calendar
  month is systematically higher or lower for any of the 17 series.
- **2020 shock:** unemployment jumps from **4.4% in March to 14.8% in April 2020** and takes until late 2021 to get
  back near 4%. Prices **fell 0.8% in April 2020**, the only clearly negative month.
- **2021–22 inflation:** CPI rose faster than usual month after month, peaking at **+1.3% in June 2022**.
- **2025 gap:** BLS didn't collect **October 2025**, so it is left blank. For CPI, **November's monthly change can't
  be computed** either, because it would need October. We don't fill these in with invented numbers.
"""


def step_box(title, text):
    return html.Details([
        html.Summary(title, style={"fontWeight": "600", "cursor": "pointer", "padding": "6px 0"}),
        dcc.Markdown(text, style={"padding": "4px 0 8px 18px"}),
    ], style={"borderBottom": "1px solid #ddd"})


table_style = dict(
    style_table={"overflowX": "auto"},
    style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto",
                "fontFamily": "sans-serif", "fontSize": 13, "padding": "6px"},
    style_header={"fontWeight": "bold", "backgroundColor": "#f2f2f2"},
)


# ---------------------------------------------------------------- layout
layout = html.Div([
    html.H2("Data & Cleaning"),
    html.P("How we checked, cleaned and prepared the four BLS datasets before any analysis."),

    dcc.Markdown(INTRO),

    html.H3("The 7 cleaning steps"),
    html.P("Click a step to read what we found and what we did."),
    html.Div([step_box(title, text) for title, text in STEPS]),

    html.H3("Chart 6 — How do seasonality and shocks show up month by month?", style={"marginTop": "28px"}),
    html.Div([
        html.Label("Metric:", style={"marginRight": "8px"}),
        dcc.Dropdown(id="chart6-metric", options=list(CHART6_OPTIONS),
                     value=CHART6_DEFAULT, clearable=False, style={"width": "360px"}),
    ], style={"display": "flex", "alignItems": "center"}),
    dcc.Graph(id="chart6-heatmap", figure=make_calendar_heatmap(CHART6_DEFAULT)),
    dcc.Markdown(CHART6_TEXT),

    html.H3("Engineered features"),
    dash_table.DataTable(data=feature_dictionary.to_dict("records"),
                         columns=[{"name": c, "id": c} for c in feature_dictionary.columns], **table_style),

    html.H3("Cleaning log", style={"marginTop": "28px"}),
    dash_table.DataTable(data=cleaning_log.to_dict("records"),
                         columns=[{"name": c, "id": c} for c in cleaning_log.columns], **table_style),

    dcc.Markdown(LIMITS, style={"marginTop": "20px"}),
], style={"maxWidth": "1100px", "margin": "0 auto", "padding": "10px 20px"})


@callback(Output("chart6-heatmap", "figure"), Input("chart6-metric", "value"))
def update_chart6(option):
    return make_calendar_heatmap(option)


# ---------------------------------------------------------------- preview
if __name__ == "__main__":
    app = Dash(__name__)
    app.title = "Data & Cleaning"
    app.layout = layout
    app.run(debug=True)