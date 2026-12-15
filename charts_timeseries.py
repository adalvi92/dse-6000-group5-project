"""
Charts 1, 2 and 9 - national time series (Owner: Adalvi)

Data: data/processed/timeseries_wide_features.csv (one row per month, one column per series,
plus *_real columns in December-2025 dollars and quits_to_layoffs).

Chart 1  Indexed multi-series line   Are wages keeping pace with prices?
Chart 2  Grouped bar                  Annual hires, quits and layoffs (JOLTS)
Chart 9  Slopegraph                   How much did each series change between two years?

October 2025: CPI (and therefore real wages) was not collected during the 2025 lapse in
appropriations. Values stay NaN (no filling); lines break and the month is shaded.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

GAP_MONTH = pd.Timestamp("2025-10-01")
GAP_START, GAP_END = pd.Timestamp("2025-09-16"), pd.Timestamp("2025-10-16")

# column -> (label, colour, line dash). Okabe-Ito + Paul Tol colour-blind-safe colours;
# wages are solid lines, prices are dashed lines.
SERIES = {
    "CPI_All_Items":               ("Prices: all items (CPI)",            "#000000", "dash"),
    "CPI_Shelter":                 ("Prices: shelter",                    "#D55E00", "dash"),
    "CPI_Food":                    ("Prices: food",                       "#56B4E9", "dash"),
    "CPI_Energy":                  ("Prices: energy",                     "#6F6F6F", "dash"),
    "CPI_Core_Ex_Food_Energy":     ("Prices: core (ex. food & energy)",   "#AA4499", "dash"),
    "Avg_Hourly_Earnings_Private": ("Wages: all private",                 "#000000", "solid"),
    "AHE_Information":             ("Wages: Information",                 "#0072B2", "solid"),
    "AHE_Manufacturing":           ("Wages: Manufacturing",               "#CC79A7", "solid"),
    "AHE_Healthcare_Social_Assist":("Wages: Healthcare & Social Assist.", "#009E73", "solid"),
    "AHE_Retail_Trade":            ("Wages: Retail Trade",                "#882255", "solid"),
    "AHE_Accommodation_Food":      ("Wages: Accommodation & Food",        "#E69F00", "solid"),
}
WAGE_COLS = [c for c in SERIES if not c.startswith("CPI_")]
CPI_COLS = [c for c in SERIES if c.startswith("CPI_")]
DEFAULT_CHART1 = ["CPI_All_Items", "CPI_Shelter", "CPI_Food",
                  "Avg_Hourly_Earnings_Private", "AHE_Information", "AHE_Accommodation_Food"]

JOLTS_FLOWS = {
    "JOLTS_Hires_k":              ("Hires",                "#0072B2"),
    "JOLTS_Quits_k":              ("Quits (voluntary)",    "#E69F00"),
    "JOLTS_Layoffs_Discharges_k": ("Layoffs & discharges", "#D55E00"),
}

SLOPE_GROUPS = {
    # key -> (subtitle unit, columns, number format, column suffix)
    "wages":  ("Average hourly earnings, US$ per hour",                   WAGE_COLS, "${:,.2f}", ""),
    "real":   ("Real average hourly earnings, December-2025 US$ per hour", WAGE_COLS, "${:,.2f}", "_real"),
    "prices": ("Consumer Price Index (1982-84 = 100)",                     CPI_COLS,  "{:,.1f}",  ""),
}


def load_timeseries(processed_dir="data/processed"):
    ts = pd.read_csv(Path(processed_dir) / "timeseries_wide_features.csv", parse_dates=["date"])
    return ts.sort_values("date").reset_index(drop=True)


def _message_figure(title, message):
    fig = go.Figure()
    fig.update_layout(
        title=dict(text=title, x=0.01), template="plotly_white",
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        annotations=[dict(text=message, x=0.5, y=0.5, xref="paper", yref="paper",
                          showarrow=False, font=dict(size=16))],
    )
    return fig


# --------------------------------------------------------------------------- Chart 1
def chart1_indexed_lines(ts, series, start, end, real=False):
    """Each series = 100 at the first month of the selected window (so lines show % change)."""
    title = "Chart 1: Are wages keeping pace with prices?"
    window = ts[(ts["date"] >= pd.Timestamp(start)) & (ts["date"] <= pd.Timestamp(end))]
    cols = [c for c in (series or []) if c in SERIES and not (real and c in CPI_COLS)]
    if window.empty or not cols:
        msg = ("Real view shows wages only - select at least one wage series."
               if real else "Select at least one series.")
        return _message_figure(title, msg)

    fig = go.Figure()
    for col in cols:
        label, color, dash = SERIES[col]
        values = window[f"{col}_real" if real else col]
        valid = values.dropna()
        if valid.empty:
            continue
        index = 100 * values / valid.iloc[0]
        fig.add_trace(go.Scatter(
            x=window["date"], y=index, name=label, mode="lines", connectgaps=False,
            line=dict(color=color, dash=dash, width=2.6 if col in WAGE_COLS else 2),
            customdata=values,
            hovertemplate=f"{label}: %{{y:.1f}} (level %{{customdata:,.2f}})<extra></extra>",
        ))

    fig.add_hline(y=100, line=dict(color="#888888", dash="dot", width=1))

    # COVID-19 shock (context) and the October 2025 data gap
    if window["date"].min() <= pd.Timestamp("2020-03-01") <= window["date"].max():
        fig.add_vrect(x0="2020-03-01", x1="2020-05-01", fillcolor="#E5E5E5", opacity=0.5,
                      line_width=0, layer="below")
        fig.add_annotation(x=pd.Timestamp("2020-04-01"), y=1, xref="x", yref="paper",
                           text="COVID-19<br>shock", showarrow=False, yanchor="top",
                           font=dict(size=10, color="#555555"))
    gap_row = window[window["date"] == GAP_MONTH]
    if not gap_row.empty:
        shown = [f"{c}_real" if real else c for c in cols]
        if gap_row[shown].isna().any(axis=None):
            fig.add_vrect(x0=GAP_START, x1=GAP_END, fillcolor="#BBBBBB", opacity=0.45,
                          line_width=0, layer="below")
            fig.add_annotation(x=GAP_MONTH, y=0.02, xref="x", yref="paper",
                               text="Oct 2025: CPI<br>not collected", showarrow=False,
                               xanchor="right", yanchor="bottom", xshift=-8,
                               font=dict(size=10, color="#444444"))

    base = pd.Timestamp(window["date"].iloc[0])
    subtitle = (f"Index: {base:%b %Y} = 100 | "
                + ("real wages in December-2025 dollars (inflation removed)" if real
                   else "nominal hourly wages (solid) vs. consumer prices (dashed)"))
    fig.update_layout(
        title=dict(text=f"{title}<br><sup>{subtitle}</sup>", x=0.01),
        template="plotly_white", hovermode="x unified",
        xaxis_title="Month",
        yaxis_title=f"Index ({base:%b %Y} = 100)",
        legend=dict(title="Series", x=1.01, y=1, xanchor="left"),
        margin=dict(l=70, r=20, t=90, b=60),
    )
    return fig


# --------------------------------------------------------------------------- Chart 2
def chart2_jolts_annual(ts, metrics, years):
    """Annual totals of monthly JOLTS flows (all 12 months required)."""
    title = "Chart 2: How did hiring, quitting and layoffs change each year?"
    metrics = [m for m in (metrics or []) if m in JOLTS_FLOWS]
    if not metrics:
        return _message_figure(title, "Select at least one measure.")
    first, last = int(years[0]), int(years[1])
    data = ts[ts["date"].dt.year.between(first, last)]
    annual = data.groupby(data["date"].dt.year)[metrics].sum(min_count=12) / 1000  # millions

    fig = go.Figure()
    for m in metrics:
        label, color = JOLTS_FLOWS[m]
        fig.add_trace(go.Bar(
            x=annual.index.astype(str), y=annual[m], name=label, marker_color=color,
            hovertemplate=f"{label}, %{{x}}: %{{y:.1f}} million<extra></extra>",
        ))
    fig.update_layout(
        barmode="group", bargap=0.2, template="plotly_white",
        title=dict(text=f"{title}<br><sup>JOLTS, total nonfarm, sum of 12 seasonally adjusted "
                        f"months, {first}-{last}</sup>", x=0.01),
        xaxis_title="Year", yaxis_title="Workers per year (millions)",
        legend=dict(orientation="h", x=0, y=1.0, xanchor="left", yanchor="bottom"),
        margin=dict(l=70, r=20, t=120, b=60),
    )
    return fig


# --------------------------------------------------------------------------- Chart 9
def _spread_labels(values, gap):
    """Push labels apart (upward) so no two are closer than `gap` - avoids overlapping text."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    pos = list(values)
    for k in range(1, len(order)):
        prev, cur = order[k - 1], order[k]
        if pos[cur] - pos[prev] < gap:
            pos[cur] = pos[prev] + gap
    return pos


def chart9_slopegraph(ts, group="wages", year_a=2019, year_b=2025):
    title = "Chart 9: How much did each series change between two years?"
    year_a, year_b = sorted([int(year_a), int(year_b)])
    if year_a == year_b:
        return _message_figure(title, "Choose two different years.")
    unit, cols, fmt, suffix = SLOPE_GROUPS[group]
    annual = ts.groupby(ts["date"].dt.year)[[c + suffix for c in cols]].mean()  # NaN months skipped
    a, b = annual.loc[year_a], annual.loc[year_b]

    lo = min(a.min(), b.min())
    hi = max(a.max(), b.max())
    gap = (hi - lo) * 0.06 if hi > lo else 1.0
    left = _spread_labels(list(a.values), gap)
    right = _spread_labels(list(b.values), gap)
    xa, xb = str(year_a), str(year_b)

    fig = go.Figure()
    annotations = []
    for i, col in enumerate(cols):
        label, color, _ = SERIES[col]
        short = label.split(": ", 1)[1]
        va, vb = float(a.iloc[i]), float(b.iloc[i])
        pct = (vb / va - 1) * 100
        fig.add_trace(go.Scatter(
            x=[xa, xb], y=[va, vb], mode="lines+markers", name=short, showlegend=False,
            line=dict(color=color, width=3), marker=dict(size=10, color=color),
            hovertemplate=f"{short}, %{{x}}: %{{y:,.2f}}<extra></extra>",
        ))
        annotations.append(dict(x=xa, y=left[i], xref="x", yref="y", showarrow=False,
                                text=f"{short}  {fmt.format(va)}", xanchor="right", xshift=-14,
                                font=dict(size=12, color=color)))
        annotations.append(dict(x=xb, y=right[i], xref="x", yref="y", showarrow=False,
                                text=f"{fmt.format(vb)}  ({pct:+.1f}%)  {short}", xanchor="left",
                                xshift=14, font=dict(size=12, color=color)))

    note = ""
    if 2025 in (year_a, year_b) and group != "wages":
        note = " | 2025 average uses the 11 months collected (October missing)"
    top = max(max(left), max(right))
    fig.update_layout(
        title=dict(text=f"{title}<br><sup>{unit} | annual averages, {year_a} vs. {year_b} | "
                        f"% change on the right{note}</sup>", x=0.01),
        template="plotly_white", annotations=annotations,
        xaxis=dict(type="category", range=[-0.08, 1.08], title="Year"),
        yaxis=dict(showticklabels=False, title=None, range=[lo - gap * 1.5, top + gap * 1.5]),
        margin=dict(l=300, r=360, t=90, b=60),
    )
    return fig
