"""
Same Sector, Different Paycheck - DSE 6000 Group 5 (Plotly Dash app)

Tabs: Introduction | Data & Cleaning | Wages vs. Inflation | Geography & Concentration |
      Occupations | Prediction

Each chart comes from its owner's module; this file only loads data, adds Dash controls,
captions and written insights, and wires the callbacks.
Run locally:  python app.py   (http://localhost:8080)
Cloud Run:    gunicorn app:server  (see Dockerfile)
"""

import os
from pathlib import Path

import geopandas as gpd
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

import charts_qcew as cq
import charts_timeseries as cts
from charts_calendermatrix import layout as chart6_layout          # also registers Chart 6 callbacks
from charts_oews import SOC_FAMILIES, chart4_wage_range, chart5_metro_scatter
from model.prediction_tab import make_prediction_layout, register_prediction_callbacks

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PROC = DATA / "processed"
SOURCE = "Source: U.S. Bureau of Labor Statistics"
TEAM = "DSE 6000 Group 5 - Akshay Dalvi, Akriti Mahto, Donzelle Collins and Nikhil Pillai"   # edit names here

# Colour-blind-safe (Okabe-Ito) sector colours, used instead of Plotly's default palette
SECTOR_COLORS = {
    "Information (Tech & Media)": "#0072B2",
    "Manufacturing": "#D55E00",
    "Healthcare & Social Assistance": "#009E73",
    "Retail Trade": "#CC79A7",
    "Accommodation & Food Services": "#E69F00",
}

# =========================================================================== data (loaded once)
ts = cts.load_timeseries(PROC)

qcew = pd.read_csv(PROC / "qcew_county_clean.csv", dtype={"area_fips": str})
counties = gpd.read_file(DATA / "geo" / "counties_2024_20m.geojson")
prepared = cq.prepare_qcew_data(qcew, counties)
prepared["industry_colors"] = SECTOR_COLORS
task3 = cq.calculate_task3(prepared["qcew_analysis"])
verify_path = PROC / "task3_verification.csv"
verification = pd.read_csv(verify_path) if verify_path.exists() else None

BASE_FIGS = {
    "c3": cq.create_chart3(prepared),
    "c7": cq.create_chart7(prepared),
    "c8": cq.create_chart8(prepared),
    "c10": cq.create_chart10(prepared["treemap_data"]),
}


def menu_labels(fig):
    return [b.label for b in fig.layout.updatemenus[0].buttons]


MENU = {key: menu_labels(fig) for key, fig in BASE_FIGS.items()}

wage_range = pd.read_csv(PROC / "oews_wage_range.csv", low_memory=False)
metro = pd.read_csv(PROC / "oews_metro_scatter.csv", low_memory=False)
MEDIANS = {}
if "a_median" in wage_range.columns:
    detailed = wage_range[wage_range["o_group"] == "detailed"]
    MEDIANS = dict(zip(detailed["occ_title"], detailed["a_median"]))
_counts = metro[metro["tot_emp"] >= 500].groupby("occ_title").size()
OCCUPATIONS = sorted(_counts[_counts >= 10].index)
DEFAULT_OCC = next((o for o in ["Software Developers", "Data Scientists"] if o in OCCUPATIONS),
                   OCCUPATIONS[0])

cleaning_log = pd.read_csv(PROC / "cleaning_log.csv")
feature_dict = pd.read_csv(PROC / "feature_dictionary.csv")


# =========================================================================== helpers
def apply_menu_choice(base_fig, label):
    """Turn a Plotly in-figure dropdown into a Dash control: apply one button's changes,
    remove the in-figure menu, drop hidden traces and let the chart resize to the page."""
    fig = go.Figure(base_fig)
    buttons = fig.layout.updatemenus[0].buttons
    button = next((b for b in buttons if b.label == label), buttons[0])
    restyle = button.args[0]
    relayout = button.args[1] if len(button.args) > 1 else {}
    for key, values in restyle.items():
        for i, trace in enumerate(fig.data):
            trace[key] = values[i % len(values)]
    fig.update_layout({k.replace(".", "_"): v for k, v in relayout.items()})
    fig.layout.updatemenus = []
    fig.update_layout(width=None, autosize=True)
    fig.data = [t for t in fig.data if t.visible is not False]
    return fig


def set_source(fig, text):
    fig.layout.annotations = [a.update(text=text) if "Source" in (a.text or "") else a
                              for a in fig.layout.annotations]
    return fig


def message_figure(text):
    fig = go.Figure()
    fig.update_layout(template="plotly_white", xaxis_visible=False, yaxis_visible=False,
                      annotations=[dict(text=text, x=0.5, y=0.5, xref="paper", yref="paper",
                                        showarrow=False, font=dict(size=16))])
    return fig


def control(label, component, width="300px"):
    return html.Div([html.Label(label, className="control-label"), component],
                    className="control", style={"minWidth": width})


def chart_card(title, question, controls, graph_id, insight, caption="", height=600):
    return html.Div([
        html.H3(title),
        html.P(question, className="question"),
        html.Div(controls, className="controls"),
        dcc.Loading(dcc.Graph(id=graph_id, style={"height": f"{height}px"},
                              config={"displaylogo": False, "responsive": True})),
        html.P(f"{SOURCE}{caption}", className="caption"),
        html.Div([html.Strong("What this shows: "), html.Span(insight)], className="insight"),
    ], className="card")


def table(df, columns):
    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=[{"name": name, "id": col} for col, name in columns],
        style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto",
                    "fontFamily": "inherit", "fontSize": "14px", "padding": "6px"},
        style_header={"fontWeight": "bold", "backgroundColor": "#EEF2F7"},
    )


# =========================================================================== insights
INSIGHTS = {
    "c1": ("From January 2019 to December 2025 overall consumer prices rose 29%, shelter 35%, food "
           "34% and energy 40%. Average private-sector pay rose 34%, slightly ahead of overall "
           "prices, but sectors split: Accommodation & Food pay rose 44%, Retail 35%, Manufacturing "
           "32% and Healthcare 31%, while Information - the highest-paid sector - rose only 29%, "
           "just matching overall inflation and falling behind shelter and food. Switch to 'Real "
           "wages': Information's purchasing power fell about 4.5% below its 2019 level by mid-2022 "
           "and only recovered in late 2025, while Accommodation & Food stayed above its 2019 level "
           "throughout (+11.5% by December 2025). The jump in average pay in April 2020 is a "
           "composition effect: millions of lower-paid workers lost jobs, raising the average."),
    "c2": ("Hiring and quitting peaked in 2022 (77 million hires, 51 million quits) as workers "
           "switched jobs for higher pay - the same period when low-wage sectors gained most "
           "against inflation in Chart 1. Layoffs spiked only in 2020 (41 million vs. 22 million in "
           "2019), almost all in March-April. By 2025 hires (63 million) and quits (38 million) had "
           "fallen below 2019 levels (70 million and 42 million) while layoffs (21 million) were "
           "back to normal: a 'low-hire, low-fire' market. The quits-to-layoffs ratio fell from 3.4 "
           "in April 2022 to about 1.9 in December 2025, signalling weaker worker bargaining power."),
    "c9": ("On annual averages, consumer prices rose about 26% between 2019 and 2025 (shelter about "
           "30%). Accommodation & Food wages rose about 39% - the most of any sector - while "
           "Information wages rose about 25%, slightly less than prices. The lowest-paid sector "
           "gained purchasing power while the highest-paid sector lost a little; choose 'Real "
           "wages' to see this directly in December-2025 dollars."),
    "c6": ("Because these series are seasonally adjusted, the heatmap highlights shocks rather than "
           "regular seasonal patterns. April 2020 stands out: unemployment jumped to 14.8% (from "
           "3.5% in February) and layoffs rose by hundreds of percent in one month. Unemployment "
           "fell back below 4% in early 2022 and stayed between 3.4% and 3.9% through 2023, then "
           "crept up from 4.0% in January 2025 to 4.5% in November 2025. October 2025 is a gray "
           "'No data' cell (not collected during the 2025 lapse in appropriations); we left it blank "
           "rather than filling it, so November's change is shown as 'n/a'."),
    "c3": ("Information has the widest spread of county wages and an extreme upper tail (San Mateo "
           "County, CA: $12,867 a week). Its employment-weighted average (black diamond, $3,394) "
           "sits far above the median county ($1,238) because the top 5% of counties hold 76% of "
           "its workers - a few high-paying hubs dominate. Healthcare is almost symmetric and has "
           "the smallest gap (21%); Retail has the narrowest spread (standard deviation $122). "
           "Accommodation & Food has the lowest median ($412) but a long right tail, including one "
           "unusual county at $8,024 - use 'Include Outliers' to see it."),
    "c7": ("High Information and Manufacturing wages cluster in a few metro hubs - Santa Clara and "
           "San Mateo counties in California lead both - while most rural counties are much lighter. "
           "Healthcare and Retail pay are spread more evenly. Extreme single-county values need "
           "care: Cottle County, TX tops Retail with only 43 workers. Each sector has its own colour "
           "scale, so compare patterns within a sector, not shades across sectors."),
    "c8": ("California has the highest median county wage in four of the five sectors (Information "
           "$1,496, Healthcare $1,160, Retail $804, Accommodation & Food $580); New York leads "
           "Manufacturing ($1,455). Ohio has the lowest medians in Information, Retail and "
           "Accommodation & Food, and Texas the lowest in Manufacturing and Healthcare. These are "
           "county-level medians (one vote per county), not cost-of-living adjusted."),
    "c10": ("Employment is concentrated: California alone holds 11.8% of the five sectors' workers, "
            "followed by Texas (8.3%), New York (6.2%) and Florida (6.1%). Information is the most "
            "concentrated - California 19.5%, New York 10.7% and Texas 7.7%, so three states hold "
            "38% of its jobs - which explains its large typical-county vs. typical-worker gap. Click "
            "a state to drill down to its counties."),
    "c4": ("Pay ranges inside a single occupation can be enormous. Securities, commodities and "
           "financial services sales agents have a $168,130 gap between the 10th and 90th "
           "percentile; computer and information research scientists $151,450; veterinarians "
           "$142,540. Medians alone hide this: two people in the same job can earn very different "
           "amounts depending on experience, employer and location. Occupations whose 90th "
           "percentile is top-coded by BLS are excluded."),
    "c5": ("Concentration does not reliably mean higher pay. Across 461 occupations (at least 10 "
           "metros, 500+ workers) the average correlation between location quotient and median wage "
           "is about -0.05. It depends on the job: software developers (+0.60) and data scientists "
           "(+0.50) earn more where they cluster (tech hubs), while pharmacy technicians (-0.60) "
           "earn less. Raise the employment floor to remove noisy small metros. Correlation is not "
           "causation."),
}


# =========================================================================== tab layouts
def intro_tab():
    path = ROOT / "docs" / "intro_and_research_questions.md"
    text = path.read_text(encoding="utf-8") if path.exists() else (
        "# Same Sector, Different Paycheck\n\n*Add docs/intro_and_research_questions.md*")
    return html.Div([
        html.Div(dcc.Markdown(text), className="card markdown"),
        html.Div([
            html.H3("How to use this app"),
            html.Ul([
                html.Li("Data & Cleaning - the 7 documented preparation steps and engineered features."),
                html.Li("Wages vs. Inflation - RQ1 (Charts 1, 2, 9 and 6)."),
                html.Li("Geography & Concentration - RQ2 and RQ3, including Task 3 (Charts 3, 7, 8, 10)."),
                html.Li("Occupations - RQ4 (Charts 4 and 5)."),
                html.Li("Prediction - RQ5: our trained model predicts a county's weekly wage."),
            ]),
        ], className="card"),
    ])


def data_tab():
    return html.Div([
        html.Div([
            html.H3("Data sources"),
            html.Ul([
                html.Li("BLS time series (CPI, CES, CPS, JOLTS): 17 monthly national series, Jan 2015 - "
                        "Dec 2025. We added 5 sector hourly-earnings series (CES) to fetch_bls_data.py."),
                html.Li("QCEW 2024 annual county employment and wages for 5 private sectors."),
                html.Li("OEWS May 2024 national, metropolitan and nonmetropolitan occupational wages."),
                html.Li("Metropolitan data: the starter 'ma' download mixes metro (area_type 4) and "
                        "nonmetropolitan (area_type 6) areas. For metro charts we extracted the "
                        "official workbook MSA_M2024_dl.xlsx from "
                        "https://www.bls.gov/oes/special-requests/oesm24ma.zip (393 metros, 814 "
                        "detailed occupations) and saved it as data/bls_oews_metro.csv; nonmetro "
                        "areas are kept in separate files."),
                html.Li("U.S. Census Bureau 2024 cartographic county boundaries (map only)."),
            ]),
        ], className="card"),
        html.Div([
            html.H3("Cleaning and preparation steps"),
            html.P("Every step below is implemented in notebooks/data_cleaning_final.ipynb and the "
                   "outputs are saved in data/processed/."),
            table(cleaning_log, [("step", "Step"), ("note", "What we found and what we did")]),
        ], className="card"),
        html.Div([
            html.H3("Engineered features"),
            table(feature_dict, [("feature", "Feature"), ("formula", "Formula"),
                                 ("meaning", "Meaning"), ("median", "Median"),
                                 ("missing", "Missing")]),
        ], className="card"),
    ])


def time_tab():
    marks = {i: str(d.year) for i, d in enumerate(ts["date"]) if d.month == 1}
    start_2019 = int(ts.index[ts["date"] == pd.Timestamp("2019-01-01")][0])
    series_options = [{"label": cts.SERIES[c][0], "value": c} for c in cts.SERIES]
    years = sorted(ts["date"].dt.year.unique())
    return html.Div([
        chart_card(
            "Chart 1 - Wages vs. prices (indexed lines)",
            "RQ1: Are sector wages keeping pace with inflation in shelter, food and energy?",
            [control("Series", dcc.Dropdown(id="c1-series", options=series_options,
                                            value=cts.DEFAULT_CHART1, multi=True), "520px"),
             control("View", dcc.RadioItems(id="c1-mode", inline=True, value="nominal",
                                            options=[{"label": " Nominal", "value": "nominal"},
                                                     {"label": " Real wages", "value": "real"}])),
             control("Time window (index = 100 at the start)",
                     dcc.RangeSlider(id="c1-range", min=0, max=len(ts) - 1, step=1,
                                     value=[start_2019, len(ts) - 1], marks=marks), "100%")],
            "c1-graph", INSIGHTS["c1"],
            " (CPI-U, CES average hourly earnings, seasonally adjusted). Gray band: October 2025 "
            "CPI not collected - left blank, not filled.", 620),
        chart_card(
            "Chart 2 - Annual job turnover (grouped bars)",
            "RQ1: How tight was the labor market before, during and after 2020?",
            [control("Measures", dcc.Checklist(id="c2-metrics", inline=True,
                                               value=list(cts.JOLTS_FLOWS),
                                               options=[{"label": f" {v[0]}", "value": k}
                                                        for k, v in cts.JOLTS_FLOWS.items()]),
                     "460px"),
             control("Years", dcc.RangeSlider(id="c2-years", min=years[0], max=years[-1], step=1,
                                              value=[years[0], years[-1]],
                                              marks={int(y): str(y) for y in years}), "100%")],
            "c2-graph", INSIGHTS["c2"], " (JOLTS)."),
        chart_card(
            "Chart 9 - Two-year comparison (slopegraph)",
            "RQ1: How much did each sector's pay and each price category shift between two years?",
            [control("Compare", dcc.RadioItems(id="c9-group", inline=True, value="wages",
                                               options=[{"label": " Wages", "value": "wages"},
                                                        {"label": " Real wages", "value": "real"},
                                                        {"label": " Prices (CPI)", "value": "prices"}]),
                     "380px"),
             control("First year", dcc.Dropdown(id="c9-a", value=2019, clearable=False,
                                                options=[int(y) for y in years]), "140px"),
             control("Second year", dcc.Dropdown(id="c9-b", value=2025, clearable=False,
                                                 options=[int(y) for y in years]), "140px")],
            "c9-graph", INSIGHTS["c9"], " (CES, CPI-U).", 620),
        html.Div([
            chart6_layout,
            html.P(f"{SOURCE} (CPI-U, CES, CPS, JOLTS, seasonally adjusted).", className="caption"),
            html.Div([html.Strong("What this shows: "), html.Span(INSIGHTS["c6"])],
                     className="insight"),
        ], className="card"),
    ])


def task3_card():
    t = task3.sort_values("gap_pct", ascending=False).copy()
    t["unweighted_median"] = t["unweighted_median"].map("${:,.0f}".format)
    t["weighted_avg"] = t["weighted_avg"].map("${:,.0f}".format)
    t["gap_pct"] = t["gap_pct"].map("{:+.0f}%".format)
    t["top5pct_county_emp_share"] = t["top5pct_county_emp_share"].map("{:.0f}%".format)
    t["counties"] = t["counties"].map("{:,}".format)
    parts = [
        html.H3("Task 3 - Typical county vs. typical worker"),
        html.P("Unweighted median: every county gets one vote (the typical county). "
               "Employment-weighted average: total payroll / (52 x total employment), so big "
               "counties count in proportion to their workers (the typical worker). Total and "
               "statewide/unassigned (000/999) rows are excluded."),
        table(t, [("industry_label", "Sector"), ("counties", "Counties"),
                  ("unweighted_median", "Median county ($/week)"),
                  ("weighted_avg", "Weighted average ($/week)"), ("gap_pct", "Gap"),
                  ("top5pct_county_emp_share", "Jobs in top 5% of counties")]),
        html.P("Information shows by far the largest gap (+174%): the typical Information worker "
               "earns $3,394 a week, almost three times the median county ($1,238), because 76% of "
               "its jobs sit in the top 5% of counties - high-paying hubs such as Santa Clara, San "
               "Mateo and New York. Healthcare has the smallest gap (+21%) because hospitals and "
               "clinics exist in nearly every county. Part of each gap also reflects mean vs. median, "
               "so concentration does not explain all of it.", className="insight"),
        html.H4("Verification against official BLS national totals (US000, private ownership)"),
    ]
    if verification is not None:
        v = verification.copy()
        for col in ["our_weekly", "bls_weekly", "difference"]:
            v[col] = v[col].map("${:,.0f}".format)
        for col in ["difference_pct", "emp_coverage_pct", "wage_coverage_pct"]:
            v[col] = v[col].map("{:.1f}%".format)
        parts.append(table(v, [("industry_label", "Sector"), ("our_weekly", "Our county sum"),
                               ("bls_weekly", "BLS US000"), ("difference", "Difference"),
                               ("difference_pct", "Difference %"),
                               ("emp_coverage_pct", "Employment covered"),
                               ("wage_coverage_pct", "Payroll covered")]))
    else:
        parts.append(html.P("Information: our county sum $3,394/week vs. BLS US000 $3,355/week "
                            "(+1.2%); our file covers 87% of national employment."))
    parts.append(html.P(
        "Our figures are close to the official totals but not identical, because BLS hides small "
        "counties for confidentiality (disclosure code 'N') and reports statewide 'unassigned' "
        "(999) workers and territories separately; those are included in US000 but not in our "
        "county file. Source: U.S. Bureau of Labor Statistics, QCEW 2024.", className="caption"))
    return html.Div(parts, className="card")


def geo_tab():
    return html.Div([
        task3_card(),
        chart_card(
            "Chart 3 - County wage distribution by sector (violin + box)",
            "RQ3: How unequal are county weekly wages within each sector, and where does the "
            "typical worker sit?",
            [control("View", dcc.RadioItems(id="c3-view", inline=True, value=MENU["c3"][0],
                                            options=MENU["c3"]), "520px")],
            "c3-graph", INSIGHTS["c3"],
            " (QCEW 2024). Violin = distribution of counties; box = quartiles; dashed line = "
            "unweighted mean; black diamond = employment-weighted average (typical worker).", 680),
        chart_card(
            "Chart 7 - Where are high- and low-wage counties? (choropleth)",
            "RQ2: Where are high- and low-wage counties clustered for each sector?",
            [control("Sector", dcc.Dropdown(id="c7-sector", options=MENU["c7"],
                                            value=MENU["c7"][0], clearable=False), "360px")],
            "c7-graph", INSIGHTS["c7"], " (QCEW 2024); U.S. Census Bureau 2024 county boundaries.",
            720),
        chart_card(
            "Chart 8 - California, Texas, New York and Ohio (histogram + box)",
            "RQ2: How do county wage distributions compare across four large states?",
            [control("Sector", dcc.Dropdown(id="c8-sector", options=MENU["c8"],
                                            value=MENU["c8"][0], clearable=False), "360px")],
            "c8-graph", INSIGHTS["c8"], " (QCEW 2024).", 760),
        chart_card(
            "Chart 10 - Where do each sector's workers work? (treemap)",
            "RQ3: How geographically concentrated is each sector's employment?",
            [control("Sector", dcc.Dropdown(id="c10-sector", options=MENU["c10"],
                                            value=MENU["c10"][0], clearable=False), "360px")],
            "c10-graph", INSIGHTS["c10"], " (QCEW 2024). Rectangle size = annual average employment.",
            760),
    ])


def occupations_tab():
    return html.Div([
        chart_card(
            "Chart 4 - Entry-level vs. senior pay (range plot)",
            "RQ4: Which occupations in our sector-linked job families have the widest gap between "
            "the 10th and 90th percentile?",
            [control("Occupation family", dcc.Dropdown(
                id="c4-soc", value="15", clearable=False,
                options=[{"label": f"{k}- {v}", "value": k} for k, v in SOC_FAMILIES.items()]),
                "340px"),
             control("Number of occupations", dcc.Slider(id="c4-topn", min=5, max=20, step=1,
                                                         value=10,
                                                         marks={5: "5", 10: "10", 15: "15", 20: "20"}),
                     "320px")],
            "c4-graph", INSIGHTS["c4"], " (OEWS national, May 2024; detailed occupations only).", 650),
        chart_card(
            "Chart 5 - Job concentration vs. pay across metros (bubble scatter)",
            "RQ4: Do metros where an occupation is concentrated (location quotient > 1) pay more?",
            [control("Occupation", dcc.Dropdown(id="c5-occ", options=OCCUPATIONS,
                                                value=DEFAULT_OCC, clearable=False), "420px"),
             control("Minimum employment per metro", dcc.Slider(
                 id="c5-floor", min=0, max=4, step=1, value=3,
                 marks={0: "100", 1: "250", 2: "500", 3: "1,000", 4: "2,500"}), "360px")],
            "c5-graph", INSIGHTS["c5"],
            " (OEWS metropolitan areas, May 2024). Bubble size = employment; small metros removed "
            "by the employment floor.", 640),
    ])


# =========================================================================== app
app = Dash(__name__, title="Same Sector, Different Paycheck", suppress_callback_exceptions=True)
server = app.server

app.layout = html.Div([
    html.Header([
        html.H1("Same Sector, Different Paycheck"),
        html.P("How industry and geography shape U.S. wages, 2015-2025 | " + TEAM),
    ], className="header"),
    dcc.Tabs(id="tabs", value="intro", children=[
        dcc.Tab(label="Introduction", value="intro"),
        dcc.Tab(label="Data & Cleaning", value="data"),
        dcc.Tab(label="Wages vs. Inflation", value="time"),
        dcc.Tab(label="Geography & Concentration", value="geo"),
        dcc.Tab(label="Occupations", value="occ"),
        dcc.Tab(label="Prediction", value="pred"),
    ]),
    html.Div(id="tab-content", className="content"),
    html.Footer(f"{SOURCE}. Data: CPI, CES, CPS, JOLTS (2015-2025), QCEW 2024, OEWS May 2024.",
                className="footer"),
])

TABS = {"intro": intro_tab, "data": data_tab, "time": time_tab, "geo": geo_tab,
        "occ": occupations_tab, "pred": make_prediction_layout}


@app.callback(Output("tab-content", "children"), Input("tabs", "value"))
def render_tab(tab):
    return TABS[tab]()


@app.callback(Output("c1-graph", "figure"), Input("c1-series", "value"),
              Input("c1-range", "value"), Input("c1-mode", "value"))
def update_c1(series, window, mode):
    start, end = ts["date"].iloc[window[0]], ts["date"].iloc[window[1]]
    return cts.chart1_indexed_lines(ts, series, start, end, real=(mode == "real"))


@app.callback(Output("c2-graph", "figure"), Input("c2-metrics", "value"), Input("c2-years", "value"))
def update_c2(metrics, years):
    return cts.chart2_jolts_annual(ts, metrics, years)


@app.callback(Output("c9-graph", "figure"), Input("c9-group", "value"),
              Input("c9-a", "value"), Input("c9-b", "value"))
def update_c9(group, year_a, year_b):
    return cts.chart9_slopegraph(ts, group, year_a, year_b)


@app.callback(Output("c3-graph", "figure"), Input("c3-view", "value"))
def update_c3(view):
    fig = apply_menu_choice(BASE_FIGS["c3"], view)
    order = prepared["industry_order"]
    t = task3.set_index("industry_label")
    for trace in fig.data:
        trace.showlegend = False
    fig.add_trace(go.Scatter(
        x=order, y=[t.loc[i, "weighted_avg"] for i in order], mode="markers",
        name="Employment-weighted average (typical worker)",
        marker=dict(symbol="diamond", size=15, color="black", line=dict(color="white", width=1.5)),
        hovertemplate="%{x}<br>Weighted average: $%{y:,.0f} per week<extra></extra>",
    ))
    fig.update_layout(showlegend=True,
                      legend=dict(orientation="h", x=0, y=1.0, xanchor="left", yanchor="bottom"))
    if view == MENU["c3"][0]:                      # focused view: make room for the diamonds
        fig.update_yaxes(range=[0, 3600], autorange=False)
    return fig


@app.callback(Output("c7-graph", "figure"), Input("c7-sector", "value"))
def update_c7(sector):
    return apply_menu_choice(BASE_FIGS["c7"], sector)


@app.callback(Output("c8-graph", "figure"), Input("c8-sector", "value"))
def update_c8(sector):
    return apply_menu_choice(BASE_FIGS["c8"], sector)


@app.callback(Output("c10-graph", "figure"), Input("c10-sector", "value"))
def update_c10(sector):
    return apply_menu_choice(BASE_FIGS["c10"], sector)


@app.callback(Output("c4-graph", "figure"), Input("c4-soc", "value"), Input("c4-topn", "value"))
def update_c4(soc, top_n):
    fig = chart4_wage_range(wage_range, soc, int(top_n))
    bar = fig.data[0]
    if bar.y is None or len(bar.y) == 0:
        return message_figure("No occupations with complete wage data in this family.")
    titles = list(bar.y)
    p10 = [row[0] for row in bar.customdata]
    p90 = [row[1] for row in bar.customdata]
    bar.update(marker_color="rgba(0,114,178,0.25)", width=0.35, showlegend=False)
    fig.add_trace(go.Scatter(x=p10, y=titles, mode="markers", name="10th percentile (entry level)",
                             marker=dict(symbol="circle", size=11, color="#E69F00"),
                             hovertemplate="%{y}<br>10th percentile: $%{x:,.0f}<extra></extra>"))
    medians = [MEDIANS.get(t) for t in titles]
    if any(m is not None for m in medians):
        fig.add_trace(go.Scatter(x=medians, y=titles, mode="markers", name="Median",
                                 marker=dict(symbol="line-ns-open", size=18,
                                             line=dict(width=3, color="#000000")),
                                 hovertemplate="%{y}<br>Median: $%{x:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=p90, y=titles, mode="markers", name="90th percentile (senior level)",
                             marker=dict(symbol="diamond", size=12, color="#D55E00"),
                             hovertemplate="%{y}<br>90th percentile: $%{x:,.0f}<extra></extra>"))
    fig.update_layout(legend=dict(orientation="h", x=0, y=1.0, xanchor="left", yanchor="bottom"),
                      margin=dict(t=130), width=None, autosize=True)
    return set_source(fig, "Source: U.S. Bureau of Labor Statistics, OEWS May 2024")


FLOORS = [100, 250, 500, 1000, 2500]


@app.callback(Output("c5-graph", "figure"), Input("c5-occ", "value"), Input("c5-floor", "value"))
def update_c5(occupation, floor_index):
    fig = chart5_metro_scatter(metro, occupation, min_employment=FLOORS[int(floor_index)])
    if not fig.data or fig.data[0].x is None or len(fig.data[0].x) == 0:
        return message_figure("No metros meet this employment floor - lower the minimum.")
    return set_source(fig, "Source: U.S. Bureau of Labor Statistics, OEWS May 2024")


register_prediction_callbacks(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=False)
