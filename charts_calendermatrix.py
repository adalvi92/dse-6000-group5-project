"""
Chart 6 — Calendar heatmap: how do seasonality and shocks (2020, 2025 gap) show up month by month?

Data: data/processed/timeseries_clean.csv (falls back to data/bls_timeseries.csv if it isn't there)
Controls: metric dropdown (10 series) + "Change from previous month" / "Level" toggle

Use it in app.py:
    from data_cleaning_tab import layout as chart6_layout
    dcc.Tab(label="...", children=chart6_layout)

Or preview it by itself:
    python data_cleaning_tab.py
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output, callback


# ---------------------------------------------------------------- load data
def find_data_dir():
    """Look for data/ in the current folder, next to this file, or one folder up."""
    here = Path(__file__).resolve().parent
    for folder in [Path.cwd(), here, here.parent]:
        if (folder / "data").exists():
            return folder / "data"
    raise FileNotFoundError("Could not find the data folder.")


DATA_DIR = find_data_dir()
PROCESSED_FILE = DATA_DIR / "processed" / "timeseries_clean.csv"

if PROCESSED_FILE.exists():
    ts = pd.read_csv(PROCESSED_FILE, parse_dates=["date"])
else:
    ts = pd.read_csv(DATA_DIR / "bls_timeseries.csv", parse_dates=["date"])


# ---------------------------------------------------------------- chart 6
# Chart 6: How do seasonality and shocks (2020, 2025 gap) show up month by month?
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Dropdown label -> (metric in timeseries_clean.csv, how to write its level, default view)
CHART6_METRICS = {
    "Unemployment rate":        ("Unemployment_Rate_Pct",       "percent",   "level"),
    "Payrolls (total nonfarm)": ("Total_Nonfarm_Payrolls_k",    "thousands", "change"),
    "Layoffs & discharges":     ("JOLTS_Layoffs_Discharges_k",  "thousands", "change"),
    "Hires":                    ("JOLTS_Hires_k",               "thousands", "change"),
    "Quits":                    ("JOLTS_Quits_k",               "thousands", "change"),
    "Job openings":             ("JOLTS_Job_Openings_k",        "thousands", "change"),
    "Hourly earnings (private)": ("Avg_Hourly_Earnings_Private", "dollars",  "change"),
    "CPI (all items)":          ("CPI_All_Items",               "index",     "change"),
    "CPI energy":               ("CPI_Energy",                  "index",     "change"),
    "CPI shelter":              ("CPI_Shelter",                 "index",     "change"),
}
CHART6_DEFAULT = "Unemployment rate"
CHART6_VIEWS = {"change": "Change from previous month", "level": "Level"}

# Month-over-month change. fill_method=None: no forward-filling over the Oct 2025 gap.
# Unemployment is already a percent, so its change is in percentage points (pp).
ts = ts.sort_values(["series_id", "date"])
ts["mom_pct"] = ts.groupby("series_id")["value"].pct_change(fill_method=None) * 100
ts["mom_pp"] = ts.groupby("series_id")["value"].diff()


def default_view(metric_label):
    return CHART6_METRICS[metric_label][2]


def calendar_matrix(metric_label, view):
    """One row per year, one column per month (1..12), plus the missing cells and their reason."""
    metric, _, _ = CHART6_METRICS[metric_label]
    rows = ts[ts["metric"] == metric]

    if view == "level":
        shown = rows["value"]
    elif metric == "Unemployment_Rate_Pct":
        shown = rows["mom_pp"]
    else:
        shown = rows["mom_pct"]

    data = pd.DataFrame({"date": rows["date"], "level": rows["value"], "shown": shown})
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month            # numeric month = calendar order

    matrix = data.pivot(index="year", columns="month", values="shown")
    matrix = matrix.reindex(columns=range(1, 13))    # always Jan..Dec
    matrix = matrix.dropna(how="all")

    # Missing cells after the first real value (Jan 2015 has no "previous month", so it is not a gap).
    # "no data" = BLS didn't collect the month; "n/a" = the change needs a month that is missing.
    first_valid = data.dropna(subset=["shown"])["date"].min()
    gaps = data[data["shown"].isna() & (data["date"] > first_valid)]
    gap_cells = [(row["year"], row["month"], "no data" if pd.isna(row["level"]) else "n/a")
                 for _, row in gaps.iterrows()]
    return matrix, gap_cells


def format_level(value, kind):
    if kind == "thousands":
        return f"{value:.1f}M"                 # already converted to millions
    if kind == "dollars":
        return f"${value:.2f}"
    return f"{value:.1f}"


def format_change(value):
    value = value + 0.0                        # turns -0.0 into 0.0
    if abs(value) >= 100:
        return f"{value:+.0f}"                 # e.g. layoffs +565
    if abs(value) >= 10:
        return f"{value:+.1f}"
    return f"{value:+.2f}"


def make_calendar_heatmap(metric_label=CHART6_DEFAULT, view=None):
    view = view or default_view(metric_label)
    metric, kind, _ = CHART6_METRICS[metric_label]
    matrix, gap_cells = calendar_matrix(metric_label, view)
    years = [str(y) for y in matrix.index]
    if view == "level" and kind == "thousands":
        matrix = matrix / 1000                 # thousands -> millions, so cells and colour bar match

    if view == "change":
        unit = " pp" if metric == "Unemployment_Rate_Pct" else "%"
        values = matrix.stack()
        # Cap the colours so 2020 doesn't wash out every other month (labels still show true values)
        cap = values.abs().quantile(0.975)
        color_args = dict(colorscale="RdBu_r", zmid=0, zmin=-cap, zmax=cap)
        bar_title = "pp" if unit == " pp" else "%"
        capped_years = sorted({year for (year, month), v in values.items() if abs(v) > cap})
    else:
        unit = {"percent": "%", "thousands": " million", "dollars": "", "index": " (index)"}[kind]
        color_args = dict(colorscale="Blues")
        bar_title = {"percent": "%", "thousands": "millions", "dollars": "$/hour", "index": "index"}[kind]
        capped_years = []

    # Cell labels and hover text
    labels, hover = [], []
    for year in matrix.index:
        label_row, hover_row = [], []
        for month in range(1, 13):
            value = matrix.loc[year, month]
            when = f"{MONTHS[month - 1]} {year}"
            if pd.isna(value):
                label_row.append("")
                hover_row.append(f"{when}: no value")
            elif view == "change":
                label_row.append(format_change(value))
                hover_row.append(f"{when}: {value + 0.0:+.2f}{unit} vs. previous month")
            else:
                label_row.append(format_level(value, kind))
                money = "$" if kind == "dollars" else ""
                hover_row.append(f"{when}: {money}{value:,.2f}{unit}")
        labels.append(label_row)
        hover.append(hover_row)

    # Number positions (0, 1, 2...) on both axes; names only in the tick labels.
    # (Text positions like y="2025" are read as the number 2025 and squash the chart.)
    fig = go.Figure(go.Heatmap(
        z=matrix.values, x=list(range(12)), y=list(range(len(years))),
        text=labels, texttemplate="%{text}", textfont=dict(size=10),
        xgap=2, ygap=2, colorbar=dict(title=bar_title), **color_args,
    ))

    # Mark every gap cell
    for year, month, reason in gap_cells:
        x, y = month - 1, list(matrix.index).index(year)
        fig.add_shape(type="rect", x0=x - 0.5, x1=x + 0.5, y0=y - 0.5, y1=y + 0.5,
                      fillcolor="rgba(120,120,120,0.35)", line=dict(color="black", width=2, dash="dot"))
        fig.add_annotation(x=x, y=y, text="No<br>data" if reason == "no data" else "n/a",
                           showarrow=False, font=dict(size=9, color="black"))
        hover[y][x] = (f"{MONTHS[x]} {year}: not collected (2025 lapse in appropriations)" if reason == "no data"
                       else f"{MONTHS[x]} {year}: change can't be computed because October 2025 is missing")
    fig.data[0].customdata = hover
    fig.data[0].hovertemplate = "%{customdata}<extra></extra>"

    # Subtitle: what the gray boxes mean (or that this series has no gap)
    if not gap_cells:
        note = "Collected normally in October 2025: no gap in this series"
    elif any(r == "n/a" for _, _, r in gap_cells):
        note = "Gray boxes: Oct 2025 not collected (2025 lapse in appropriations); Nov 2025 change can't be computed"
    else:
        note = "Gray box: Oct 2025 not collected (2025 lapse in appropriations), left blank"
    if capped_years:
        years_text = ", ".join(str(y) for y in capped_years)
        note += f" · colour scale capped at ±{cap:.2g}{unit.strip()} (a few months in {years_text} go beyond it)"

    view_name = "month-over-month change" if view == "change" else "level"
    fig.update_xaxes(tickvals=list(range(12)), ticktext=MONTHS, side="top")
    fig.update_yaxes(tickvals=list(range(len(years))), ticktext=years, autorange="reversed")
    fig.update_layout(
        title=dict(text=f"Chart 6 — {metric_label}, {view_name}<br><sup>{note}</sup>"),
        plot_bgcolor="white", height=560, margin=dict(t=110, l=60, r=20, b=30),
    )
    return fig


# ---------------------------------------------------------------- layout
layout = html.Div([
    html.H3("Chart 6 — How do seasonality and shocks show up month by month?"),
    html.Div([
        html.Label("Metric:", style={"marginRight": "8px"}),
        dcc.Dropdown(id="chart6-metric", options=list(CHART6_METRICS),
                     value=CHART6_DEFAULT, clearable=False, style={"width": "280px"}),
        html.Label("Show:", style={"margin": "0 8px 0 24px"}),
        dcc.RadioItems(id="chart6-view",
                       options=[{"label": name, "value": key} for key, name in CHART6_VIEWS.items()],
                       value=default_view(CHART6_DEFAULT), inline=True,
                       inputStyle={"marginRight": "4px"}, labelStyle={"marginRight": "14px"}),
    ], style={"display": "flex", "alignItems": "center", "flexWrap": "wrap", "gap": "6px"}),
    dcc.Graph(id="chart6-heatmap", figure=make_calendar_heatmap(CHART6_DEFAULT)),
], style={"maxWidth": "1100px", "margin": "0 auto", "padding": "10px 20px"})


@callback(Output("chart6-view", "value"), Input("chart6-metric", "value"))
def chart6_default_view(metric_label):
    # Picking a metric switches to its most useful view (level for unemployment, change for the rest)
    return default_view(metric_label)


@callback(Output("chart6-heatmap", "figure"), Input("chart6-metric", "value"), Input("chart6-view", "value"))
def update_chart6(metric_label, view):
    return make_calendar_heatmap(metric_label, view)


# ---------------------------------------------------------------- preview
if __name__ == "__main__":
    app = Dash(__name__)
    app.title = "Chart 6"
    app.layout = layout
    app.run(debug=True)
