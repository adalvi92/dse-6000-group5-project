import plotly.express as px
import pandas as pd
import plotly.graph_objects as go

SOC_FAMILIES = {'15': 'Computer and Mathematical', '29': 'Healthcare Practitioners', '51': 'Production', '41': 'Sales and Related', '35': 'Food Preparation and Serving'}

def chart4_wage_range(df, soc_family="15", top_n=10):

    df = df.copy()

    df = df[df["o_group"] == "detailed"].copy()

    df = df.dropna(subset=["a_pct10", "a_pct90"])

    df = df[
        (df["a_pct10"] > 0) &
        (df["a_pct90"] >= df["a_pct10"])
    ].copy()

    df["soc_family"] = df["occ_code"].str[:2]

    df["wage_gap"] = df["a_pct90"] - df["a_pct10"]

    selected = df[
        df["soc_family"] == soc_family
    ].nlargest(top_n, "wage_gap")

    selected = selected.sort_values("wage_gap")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        y=selected["occ_title"],
        x=selected["wage_gap"],
        base=selected["a_pct10"],
        orientation="h",
        marker_color="#0072B2",
        name="10th–90th percentile",
        customdata=selected[["a_pct10", "a_pct90"]],
        hovertemplate=(
            "<b>%{y}</b><br>"
            "10th percentile: $%{customdata[0]:,.0f}<br>"
            "90th percentile: $%{customdata[1]:,.0f}<br>"
            "Wage gap: $%{x:,.0f}"
            "<extra></extra>"
        )
    ))

    fig.update_layout(
        title=(
            "Occupational Wage Ranges"
            "<br><sup>"
            + SOC_FAMILIES[soc_family]
            + " | 10th–90th percentile | Ranked by wage gap</sup>"
        ),
        xaxis_title="Annual Wage (USD)",
        yaxis_title="Occupation",
        xaxis_tickprefix="$",
        xaxis_tickformat=",",
        template="plotly_white",
        height=max(500, top_n * 40 + 150),
        margin=dict(l=20, r=30, t=90, b=100),
        annotations=[
            dict(
                text="Source: BLS OEWS, May 2024",
                x=0,
                y=-0.18,
                xref="paper",
                yref="paper",
                showarrow=False,
                xanchor="left"
            )
        ]
    )

    return fig


def chart5_metro_scatter(df, occupation, min_employment=100):

    plot_data = df[
        (df["occ_title"] == occupation) &
        (df["tot_emp"] >= min_employment)
    ].copy()

    fig = px.scatter(
        plot_data,
        x="loc_quotient",
        y="a_median",
        size="tot_emp",
        size_max=45,
        hover_name="area_title",
        hover_data={
            "loc_quotient": ":.2f",
            "a_median": ":$,.0f",
            "tot_emp": ":,.0f"
        },
        labels={
            "loc_quotient": "Location Quotient",
            "a_median": "Median Annual Wage (USD)",
            "tot_emp": "Total Employment"
        },
        color_discrete_sequence=["#0072B2"],
        template="plotly_white"
    )

    fig.update_traces(
        marker=dict(
            opacity=0.65,
            line=dict(width=0.8, color="white")
        )
    )

    fig.add_vline(
        x=1,
        line_dash="dash",
        line_color="#666666",
        annotation_text="National concentration (LQ = 1)",
        annotation_position="top right"
    )

    fig.update_layout(
        title=dict(
            text=(
                "Occupational Concentration vs. Median Wage"
                f"<br><sup>{occupation} | "
                f"{len(plot_data)} metropolitan areas | "
                "Bubble size represents employment</sup>"
            ),
            x=0.02
        ),
        height=600,
        font=dict(size=13),
        margin=dict(l=80, r=40, t=110, b=110),
        hoverlabel=dict(bgcolor="white")
    )

    fig.update_yaxes(tickformat="$,.0f")
    fig.update_xaxes(rangemode="tozero")

    fig.add_annotation(
        text="Source: BLS OEWS, May 2024",
        xref="paper",
        yref="paper",
        x=0,
        y=-0.20,
        showarrow=False,
        font=dict(size=12)
    )

    return fig

