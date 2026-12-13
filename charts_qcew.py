"""
QCEW County-Level Analysis and Visualizations

Data source:
U.S. Bureau of Labor Statistics (BLS)
2024 Quarterly Census of Employment and Wages (QCEW)

Geographic source:
U.S. Census Bureau, 2024 county boundaries

This module provides reusable data preparation,
analytical calculations, and interactive visualizations
for selected private-sector industries.
"""

# ============================================================
# SECTION 1: LIBRARY IMPORTS
# ============================================================

import json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from plotly.subplots import make_subplots
from plotly.colors import sample_colorscale


# ============================================================
# SECTION 2: DATA PREPARATION
# ============================================================

def prepare_qcew_data(qcew, counties):

    # 1. Define industry colors and ordering

    industry_colors = {
        'Information (Tech & Media)': '#636EFA',
        'Manufacturing': '#EF553B',
        'Healthcare & Social Assistance': '#00CC96',
        'Retail Trade': '#AB63FA',
        'Accommodation & Food Services': '#FFA15A'
    }

    industry_order = list(industry_colors.keys())

    # 2. Prepare primary analytical dataset

    qcew_analysis = qcew[
        qcew['industry_label'] != 'Total All Industries'
    ].copy()

    qcew_analysis['state_fips'] = (
        qcew_analysis['area_fips'].str[:2]
    )

    # 3. Prepare outlier-filtered dataset

    qcew_no_outliers = qcew_analysis[
        qcew_analysis['outlier'] == False
    ].copy()

    # 4. Prepare geographic boundaries

    counties = counties.copy()
    counties = counties.to_crs(epsg=4326)

    if 'GEOID' in counties.columns:
        counties = counties.set_index('GEOID')

    counties_geojson = json.loads(
        counties.to_json()
    )

    # 5. Prepare county names

    county_names = counties[
        ['NAME', 'STATEFP']
    ].reset_index()

    county_names = county_names.rename(
        columns={
            'GEOID': 'area_fips',
            'NAME': 'county_name',
            'STATEFP': 'state_code'
        }
    )

    # 6. Prepare state abbreviations

    state_abbreviations = {
        '01': 'AL', '02': 'AK', '04': 'AZ',
        '05': 'AR', '06': 'CA', '08': 'CO',
        '09': 'CT', '10': 'DE', '11': 'DC',
        '12': 'FL', '13': 'GA', '15': 'HI',
        '16': 'ID', '17': 'IL', '18': 'IN',
        '19': 'IA', '20': 'KS', '21': 'KY',
        '22': 'LA', '23': 'ME', '24': 'MD',
        '25': 'MA', '26': 'MI', '27': 'MN',
        '28': 'MS', '29': 'MO', '30': 'MT',
        '31': 'NE', '32': 'NV', '33': 'NH',
        '34': 'NJ', '35': 'NM', '36': 'NY',
        '37': 'NC', '38': 'ND', '39': 'OH',
        '40': 'OK', '41': 'OR', '42': 'PA',
        '44': 'RI', '45': 'SC', '46': 'SD',
        '47': 'TN', '48': 'TX', '49': 'UT',
        '50': 'VT', '51': 'VA', '53': 'WA',
        '54': 'WV', '55': 'WI', '56': 'WY'
    }

    # 7. Prepare county-level mapping dataset

    qcew_map = qcew_analysis.copy()

    qcew_map['area_fips'] = (
        qcew_map['area_fips']
        .astype(str)
        .str.zfill(5)
    )

    qcew_map = qcew_map.merge(
        county_names,
        on='area_fips',
        how='left',
        validate='many_to_one'
    )

    qcew_map['state_abbr'] = (
        qcew_map['area_fips']
        .str[:2]
        .map(state_abbreviations)
    )

    qcew_map['county_display'] = (
        qcew_map['county_name'] + ', ' +
        qcew_map['state_abbr']
    )

    # 8. Prepare industry-specific map datasets

    map_industries = industry_order.copy()

    map_data = {
        industry: qcew_map[
            qcew_map['industry_label'] == industry
        ].copy()
        for industry in map_industries
    }

    # 9. Define industry-specific map color limits

    industry_color_max = {
        'Information (Tech & Media)': 4000,
        'Manufacturing': 3000,
        'Healthcare & Social Assistance': 1750,
        'Retail Trade': 1000,
        'Accommodation & Food Services': 900
    }

    # 10. Prepare Chart 7 dropdown controls

    hover_columns = [
        'county_display',
        'annual_avg_emplvl',
        'annual_avg_estabs',
        'industry_label'
    ]

    industry_buttons_adjusted = []

    for industry in map_industries:

        selected_data = map_data[industry]
        color_max = industry_color_max[industry]

        industry_buttons_adjusted.append(
            dict(
                label=industry,
                method='update',
                args=[
                    {
                        'locations': [
                            selected_data['area_fips'].tolist()
                        ],
                        'z': [
                            selected_data[
                                'annual_avg_wkly_wage'
                            ].tolist()
                        ],
                        'customdata': [
                            selected_data[
                                hover_columns
                            ].values.tolist()
                        ]
                    },
                    {
                        'coloraxis.cmin': 0,
                        'coloraxis.cmax': color_max,
                        'coloraxis.colorbar.tickvals': [
                            color_max * i / 5
                            for i in range(6)
                        ],
                        'coloraxis.colorbar.ticktext': [
                            f'${color_max * i / 5:,.0f}'
                            for i in range(5)
                        ] + [f'${color_max:,}+'],
                        'title.text': (
                            'Chart 7: County-Level Weekly Wages'
                            '<br><sup>2024 QCEW | '
                            + industry + '</sup>'
                        )
                    }
                ]
            )
        )

    # 11. Prepare four-state dataset for Chart 8

    state_mapping = {
        '06': 'California',
        '48': 'Texas',
        '36': 'New York',
        '39': 'Ohio'
    }

    qcew_states = qcew_analysis.copy()

    qcew_states['state_fips'] = (
        qcew_states['area_fips'].str[:2]
    )

    qcew_states = qcew_states[
        qcew_states['state_fips'].isin(
            state_mapping.keys()
        )
    ].copy()

    qcew_states['state_name'] = (
        qcew_states['state_fips'].map(state_mapping)
    )

    # 12. Define complete state name mapping

    state_fips_mapping = {
        '01': 'Alabama',
        '02': 'Alaska',
        '04': 'Arizona',
        '05': 'Arkansas',
        '06': 'California',
        '08': 'Colorado',
        '09': 'Connecticut',
        '10': 'Delaware',
        '11': 'District of Columbia',
        '12': 'Florida',
        '13': 'Georgia',
        '15': 'Hawaii',
        '16': 'Idaho',
        '17': 'Illinois',
        '18': 'Indiana',
        '19': 'Iowa',
        '20': 'Kansas',
        '21': 'Kentucky',
        '22': 'Louisiana',
        '23': 'Maine',
        '24': 'Maryland',
        '25': 'Massachusetts',
        '26': 'Michigan',
        '27': 'Minnesota',
        '28': 'Mississippi',
        '29': 'Missouri',
        '30': 'Montana',
        '31': 'Nebraska',
        '32': 'Nevada',
        '33': 'New Hampshire',
        '34': 'New Jersey',
        '35': 'New Mexico',
        '36': 'New York',
        '37': 'North Carolina',
        '38': 'North Dakota',
        '39': 'Ohio',
        '40': 'Oklahoma',
        '41': 'Oregon',
        '42': 'Pennsylvania',
        '44': 'Rhode Island',
        '45': 'South Carolina',
        '46': 'South Dakota',
        '47': 'Tennessee',
        '48': 'Texas',
        '49': 'Utah',
        '50': 'Vermont',
        '51': 'Virginia',
        '53': 'Washington',
        '54': 'West Virginia',
        '55': 'Wisconsin',
        '56': 'Wyoming'
    }

    # 13. Prepare employment treemap dataset

    treemap_data = pd.concat(
        map_data.values(),
        ignore_index=True
    )

    treemap_data['area_fips'] = (
        treemap_data['area_fips']
        .astype(str)
        .str.zfill(5)
    )

    treemap_data['state_fips'] = (
        treemap_data['area_fips'].str[:2]
    )

    treemap_data = treemap_data[
        treemap_data['annual_avg_emplvl'] > 0
    ].copy()

    treemap_data['state_name'] = (
        treemap_data['state_fips'].map(
            state_fips_mapping
        )
    )

    # Validate geographic coverage

    geo_fips = {
        str(feature['id'])
        for feature in counties_geojson['features']
    }

    county_fips = set(qcew_map['area_fips'])

    unmatched_counties = county_fips.difference(
        geo_fips
    )

    if unmatched_counties:

        raise ValueError(
            f'{len(unmatched_counties)} counties '
            'do not match the geographic boundaries.'
        )

    # Validate county and state names

    if treemap_data['county_name'].isna().any():

        raise ValueError('Missing county names detected.')

    if treemap_data['state_name'].isna().any():

        raise ValueError('Missing state names detected.')

    # Validate duplicate records

    if treemap_data.duplicated(
        subset=['area_fips', 'industry_label']
    ).any():

        raise ValueError(
            'Duplicate county-industry records detected.'
        )
    # 14. Return all prepared data and configurations

    return {
        'qcew_analysis': qcew_analysis,
        'qcew_no_outliers': qcew_no_outliers,
        'qcew_map': qcew_map,
        'qcew_states': qcew_states,
        'map_data': map_data,
        'treemap_data': treemap_data,
        'counties_geojson_2024': counties_geojson,
        'industry_colors': industry_colors,
        'industry_order': industry_order,
        'map_industries': map_industries,
        'industry_color_max': industry_color_max,
        'industry_buttons_adjusted': industry_buttons_adjusted
    }

    prepared_data = prepare_qcew_data(
    qcew,
    counties_2024
)



# ============================================================
# SECTION 3: ANALYTICAL CALCULATIONS
# ============================================================

def calculate_task3(df):

    data = df.copy()
    results = []

    for industry, group in data.groupby('industry_label'):

        # Calculate industry totals
        counties = group['area_fips'].nunique()
        total_wages = group['total_annual_wages'].sum()
        total_emp = group['annual_avg_emplvl'].sum()

        # Calculate wage statistics
        unweighted_median = group[
            'annual_avg_wkly_wage'
        ].median()

        weighted_avg = total_wages / (total_emp * 52)

        gap = weighted_avg - unweighted_median
        gap_pct = (gap / unweighted_median) * 100

        # Rank counties by employment
        ranked = group.sort_values(
            'annual_avg_emplvl',
            ascending=False
        )

        # Identify the top 5% of counties
        top_n = max(1, int(counties * 0.05))

        top_counties = ranked.head(top_n)

        # Calculate employment concentration
        top_share = (
            top_counties['annual_avg_emplvl'].sum()
            / total_emp
        ) * 100

        results.append({
            'industry_label': industry,
            'counties': counties,
            'unweighted_median': unweighted_median,
            'total_wages': total_wages,
            'total_emp': total_emp,
            'weighted_avg': weighted_avg,
            'gap': gap,
            'gap_pct': gap_pct,
            'top_5pct_counties': top_n,
            'top5pct_county_emp_share': top_share
        })

    return pd.DataFrame(results)



# ============================================================
# SECTION 4: INTERACTIVE VISUALIZATIONS
# ============================================================

def create_chart3(prepared_data):
    # 1. Retrieve consolidated data and configurations
    qcew_all = prepared_data['qcew_analysis']
    qcew_no_outliers = prepared_data['qcew_no_outliers']
    industry_colors = prepared_data['industry_colors']
    industry_order = prepared_data['industry_order']

    # 2. Create violin plots using all observations
    fig_all = px.violin(
        qcew_all,
        x='industry_label',
        y='annual_avg_wkly_wage',
        color='industry_label',
        box=True,
        points=False,
        color_discrete_map=industry_colors,
        category_orders={
            'industry_label': industry_order
        }
    )

    # 3. Create violin plots excluding flagged outliers
    fig_clean = px.violin(
        qcew_no_outliers,
        x='industry_label',
        y='annual_avg_wkly_wage',
        color='industry_label',
        box=True,
        points=False,
        color_discrete_map=industry_colors,
        category_orders={
            'industry_label': industry_order
        }
    )

    # 4. Combine both sets of violin plots
    fig = go.Figure()

    for trace in fig_all.data:
        trace.visible = True
        fig.add_trace(trace)

    for trace in fig_clean.data:
        trace.visible = False
        fig.add_trace(trace)

    # 5. Define trace visibility arrays
    all_visible = (
        [True] * len(fig_all.data)
        + [False] * len(fig_clean.data)
    )

    clean_visible = (
        [False] * len(fig_all.data)
        + [True] * len(fig_clean.data)
    )

    # 6. Define titles
    base_title = 'Chart 3: Weekly Wage Distribution by Industry'
    focused_title = (
        base_title
        + '<br><sup>2024 QCEW | Focused view covers '
        + 'over 99% of observations</sup>'
    )
    all_title = (
        base_title
        + '<br><sup>2024 QCEW | All observations included</sup>'
    )
    clean_title = (
        base_title
        + '<br><sup>2024 QCEW | Flagged outliers excluded</sup>'
    )

    # 7. Format violin plots
    fig.update_traces(
        spanmode='hard',
        width=0.75,
        opacity=0.8,
        scalemode='width',
        meanline_visible=True,
        line_width=1.5
    )

    # 8. Configure chart layout
    fig.update_layout(
        title=dict(
            text=focused_title,
            font=dict(size=22)
        ),
        template='plotly_white',
        width=1100,
        height=700,
        font=dict(size=13),
        showlegend=False,

        xaxis=dict(
            title='Industry',
            tickangle=0,
            categoryorder='array',
            categoryarray=industry_order,
            tickmode='array',
            tickvals=industry_order,
            ticktext=[
                'Information',
                'Manufacturing',
                'Healthcare',
                'Retail Trade',
                'Accommodation<br>& Food Services'
            ]
        ),

        yaxis=dict(
            title='Average Weekly Wage ($)',
            range=[0, 3000],
            autorange=False,
            dtick=500,
            tickprefix='$',
            tickformat=',.0f'
        ),

        margin=dict(
            l=90,
            r=50,
            t=140,
            b=100
        ),

        # Dropdown menu
        updatemenus=[
            dict(
                buttons=[
                    dict(
                        label='Focused View',
                        method='update',
                        args=[
                            {'visible': all_visible},
                            {
                                'yaxis.range': [0, 3000],
                                'yaxis.autorange': False,
                                'yaxis.dtick': 500,
                                'title.text': focused_title
                            }
                        ]
                    ),
                    dict(
                        label='Include Outliers',
                        method='update',
                        args=[
                            {'visible': all_visible},
                            {
                                'yaxis.autorange': True,
                                'yaxis.dtick': 2000,
                                'title.text': all_title
                            }
                        ]
                    ),
                    dict(
                        label='Exclude Flagged Outliers',
                        method='update',
                        args=[
                            {'visible': clean_visible},
                            {
                                'yaxis.autorange': True,
                                'yaxis.dtick': 2000,
                                'title.text': clean_title
                            }
                        ]
                    )
                ],
                active=0,
                direction='down',
                showactive=True,
                x=1,
                xanchor='right',
                y=1.15,
                yanchor='top'
            )
        ]
    )

    return fig


def create_chart7(prepared_data):
    # 1. Retrieve consolidated data and configurations
    map_data = prepared_data['map_data']
    counties_geojson_2024 = prepared_data['counties_geojson_2024']
    map_industries = prepared_data['map_industries']
    industry_buttons_adjusted = prepared_data['industry_buttons_adjusted']

    # 2. Extract initial data setup
    initial_industry = map_industries[0]
    initial_data = map_data[initial_industry]

    hover_columns = [
        'county_display',
        'annual_avg_emplvl',
        'annual_avg_estabs',
        'industry_label'
    ]

    # 3. Create initial choropleth trace
    fig = go.Figure(
        go.Choropleth(
            geojson=counties_geojson_2024,
            locations=initial_data['area_fips'],
            featureidkey='id',
            z=initial_data['annual_avg_wkly_wage'],
            customdata=initial_data[hover_columns].values,
            coloraxis='coloraxis',
            marker_line_width=0.2,
            marker_line_color='white',
            hovertemplate=(
                '<b>%{customdata[0]}</b><br>'
                'Industry: %{customdata[3]}<br>'
                'County FIPS: %{location}<br>'
                'Weekly Wage: $%{z:,.0f}<br>'
                'Employment: %{customdata[1]:,.0f}<br>'
                'Establishments: %{customdata[2]:,.0f}'
                '<extra></extra>'
            )
        )
    )

    # 4. Configure USA geographic parameters
    fig.update_geos(
        scope='usa',
        showland=True,
        landcolor='#D3D3D3',
        showlakes=True,
        lakecolor='white',
        showsubunits=True,
        subunitcolor='#777777',
        subunitwidth=0.6
    )

    # 5. Configure complete layout, color axis, and dropdown
    fig.update_layout(
        title=dict(
            text=(
                'Chart 7: County-Level Weekly Wages'
                '<br><sup>2024 QCEW | '
                + initial_industry + '</sup>'
            ),
            x=0.02
        ),
        template='plotly_white',
        width=1200,
        height=750,
        coloraxis=dict(
            cmin=0,
            cmax=4000,
            colorscale='Blues',
            colorbar=dict(
                title='Weekly Wage',
                tickvals=[0, 800, 1600, 2400, 3200, 4000],
                ticktext=['$0', '$800', '$1,600', '$2,400', '$3,200', '$4,000+']
            )
        ),
        updatemenus=[
            dict(
                buttons=industry_buttons_adjusted,
                direction='down',
                active=0,
                showactive=True,
                x=1.0,
                y=1.12,
                xanchor='right',
                yanchor='top'
            )
        ],
        annotations=[
            dict(
                text=(
                    'Source: U.S. Bureau of Labor Statistics, '
                    '2024 QCEW | 2024 U.S. Census Bureau boundaries'
                    '<br>Gray: No available wage observation | '
                    'Color scale varies by industry'
                    '<br>Wages above the scale maximum '
                    'use the darkest shade'
                ),
                x=0.5,
                y=-0.05,
                xref='paper',
                yref='paper',
                showarrow=False,
                font=dict(size=11),
                align='center'
            )
        ],
        margin=dict(l=20, r=20, t=120, b=110)
    )

    return fig


def create_chart8(prepared_data):
    # 1. Retrieve consolidated data and configurations
    qcew_states = prepared_data['qcew_states']

    # State configuration
    state_order = ['California', 'Texas', 'New York', 'Ohio']
    state_colors = {
        'California': '#0072B2',
        'Texas': '#E69F00',
        'New York': '#009E73',
        'Ohio': '#CC79A7'
    }

    # Industry options and formatting boundaries
    industry_options = [
        'All Selected Industries',
        'Information (Tech & Media)',
        'Manufacturing',
        'Healthcare & Social Assistance',
        'Retail Trade',
        'Accommodation & Food Services'
    ]
    histogram_settings = {
        'All Selected Industries': (5000, 250),
        'Information (Tech & Media)': (5000, 250),
        'Manufacturing': (3500, 175),
        'Healthcare & Social Assistance': (1750, 87.5),
        'Retail Trade': (1250, 62.5),
        'Accommodation & Food Services': (1000, 50)
    }

    # 2. Initialize subplot layout
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.25, 0.75],
        vertical_spacing=0.06
    )

    # 3. Create subplots and histogram/box traces for each industry view
    for industry_index, industry in enumerate(industry_options):
        if industry == 'All Selected Industries':
            industry_data = qcew_states.copy()
        else:
            industry_data = qcew_states[
                qcew_states['industry_label'] == industry
            ].copy()

        wage_max, bin_width = histogram_settings[industry]
        full_max = max(wage_max, industry_data['annual_avg_wkly_wage'].max())
        bin_end = np.ceil(full_max / bin_width) * bin_width

        for state in state_order:
            wages = industry_data.loc[
                industry_data['state_name'] == state,
                'annual_avg_wkly_wage'
            ].dropna()

            visible = (industry_index == 0)

            # Horizontal box plot
            fig.add_trace(
                go.Box(
                    x=wages,
                    y=[state] * len(wages),
                    name=state,
                    orientation='h',
                    marker_color=state_colors[state],
                    line_color=state_colors[state],
                    boxpoints=False,
                    legendgroup=state,
                    showlegend=False,
                    visible=visible
                ),
                row=1,
                col=1
            )

            # Semi-transparent overlaid histogram
            fig.add_trace(
                go.Histogram(
                    x=wages,
                    name=state,
                    histnorm='percent',
                    autobinx=False,
                    xbins=dict(
                        start=0,
                        end=bin_end,
                        size=bin_width
                    ),
                    marker=dict(
                        color=state_colors[state],
                        line=dict(width=0)
                    ),
                    opacity=0.45,
                    legendgroup=state,
                    showlegend=True,
                    visible=visible,
                    hovertemplate=(
                        state +
                        '<br>Weekly wage: $%{x:,.0f}' +
                        '<br>Observations: %{y:.2f}%' +
                        '<extra></extra>'
                    )
                ),
                row=2,
                col=1
            )

    # 4. Generate dropdown menu items
    buttons = []
    traces_per_industry = len(state_order) * 2

    for i, industry in enumerate(industry_options):
        visibility = [False] * len(fig.data)
        start = i * traces_per_industry
        end = start + traces_per_industry
        visibility[start:end] = [True] * traces_per_industry

        wage_max, bin_width = histogram_settings[industry]

        buttons.append(
            dict(
                label=industry,
                method='update',
                args=[
                    {'visible': visibility},
                    {
                        'title.text': (
                            'Chart 8: Weekly Wage Distribution by State' 
                            '<br><sup>2024 QCEW | ' + industry + '</sup>'
                        ),
                        'xaxis.range': [0, wage_max],
                        'xaxis2.range': [0, wage_max],
                        'xaxis.autorange': False,
                        'xaxis2.autorange': False,
                        'yaxis2.autorange': True
                    }
                ]
            )
        )

    # 5. Format layout configurations
    fig.update_layout(
        title=dict(
            text=(
                'Chart 8: Weekly Wage Distribution by State' 
                '<br><sup>2024 QCEW | All Selected Industries</sup>'
            ),
            x=0.05
        ),
        template='plotly_white',
        barmode='overlay',
        bargap=0,
        width=1200,
        height=800,
        margin=dict(l=100, r=50, t=120, b=170),
        updatemenus=[
            dict(
                buttons=buttons,
                direction='down',
                active=0,
                x=1,
                xanchor='right',
                y=1.12,
                yanchor='top',
                showactive=True
            )
        ],
        legend=dict(
            title='State',
            orientation='h',
            x=0.5,
            xanchor='center',
            y=-0.14,
            yanchor='top',
            groupclick='togglegroup'
        ),
        annotations=[
            dict(
                text=(
                    'Source: U.S. Bureau of Labor Statistics, 2024 QCEW' 
                    '<br>Focused wage ranges; all observations retained in calculations.'
                ),
                x=0.5,
                y=-0.26,
                xref='paper',
                yref='paper',
                showarrow=False,
                font=dict(size=11),
                align='center'
            )
        ]
    )

    fig.update_yaxes(
        categoryorder='array',
        categoryarray=state_order,
        autorange='reversed',
        title_text='',
        row=1,
        col=1
    )
    fig.update_yaxes(
        title_text='County-Industry Observations (%)',
        ticksuffix='%',
        rangemode='tozero',
        row=2,
        col=1
    )
    fig.update_xaxes(
        range=[0, 5000],
        tickprefix='$',
        tickformat=',.0f',
        autorange=False,
        showgrid=False
    )
    fig.update_xaxes(
        title_text='Average Weekly Wage ($)',
        row=2,
        col=1
    )

    return fig


def create_chart10(treemap_data):

    # Prepare visualization data
    chart10_data = treemap_data.copy()
    chart10_data['country'] = 'United States'

    # Define industry dropdown options
    industry_options = ['All Selected Industries'] + sorted(
        chart10_data['industry_label'].unique().tolist()
    )

    # Define sequential blue color palette
    blue_palette = [
        '#BDD7EE',
        '#91BDE0',
        '#649DCE',
        '#397DB8',
        '#2160A0',
        '#174578'
    ]

    # Initialize figure
    fig = go.Figure()

    # Create a treemap for each industry
    for i, industry in enumerate(industry_options):

        if industry == 'All Selected Industries':
            filtered = chart10_data.copy()
        else:
            filtered = chart10_data[
                chart10_data['industry_label'] == industry
            ].copy()

        # Aggregate employment at the county level
        filtered = (
            filtered.groupby(
                ['country', 'state_name', 'county_name'],
                as_index=False
            )['annual_avg_emplvl'].sum()
        )

        # Build geographic hierarchy
        temp_fig = px.treemap(
            filtered,
            path=['country', 'state_name', 'county_name'],
            values='annual_avg_emplvl'
        )

        trace = temp_fig.data[0]

        # Apply approved trace formatting
        trace.update(
            visible=(i == 0),
            maxdepth=2,
            texttemplate='%{label}<br>%{percentParent:.1%}',
            textfont=dict(size=12),
            hovertemplate=(
                '<b>%{label}</b><br>'
                'Employment: %{value:,.0f}<br>'
                'Share of parent: %{percentParent:.1%}<br>'
                'National share: %{percentRoot:.1%}'
                '<extra></extra>'
            ),
            pathbar=dict(visible=True)
        )

        # Apply sequential blue palette
        values = np.array(trace.values, dtype=float)
        parents = np.array(trace.parents)

        colors = ['#E5E7EB'] * len(values)

        # Normalize employment within sibling groups
        for parent in np.unique(parents):

            if parent == '':
                continue

            indices = np.where(parents == parent)[0]
            group_values = values[indices]

            maximum = group_values.max()

            if maximum > 0:

                normalized = group_values / maximum

                group_colors = sample_colorscale(
                    blue_palette,
                    normalized.tolist()
                )

                for index, color in zip(
                    indices, group_colors
                ):
                    colors[index] = color

        trace.marker.colors = colors
        trace.marker.colorscale = None
        trace.marker.showscale = False
        trace.marker.line.color = 'white'
        trace.marker.line.width = 1.5
        trace.root.color = '#E5E7EB'

        fig.add_trace(trace)

    # Create industry dropdown
    buttons = []

    for i, industry in enumerate(industry_options):

        visibility = [
            j == i for j in range(len(industry_options))
        ]

        buttons.append(
            dict(
                label=industry,
                method='update',
                args=[
                    {'visible': visibility},
                    {
                        'title.text': (
                            'Chart 10: Geographic Employment Concentration'
                            f'<br><sup>2024 QCEW | {industry}</sup>'
                        )
                    }
                ]
            )
        )

    # Apply final figure layout
    fig.update_layout(
        title=dict(
            text=(
                'Chart 10: Geographic Employment Concentration'
                '<br><sup>2024 QCEW | All Selected Industries</sup>'
            ),
            x=0.05,
            y=0.96
        ),

        template='plotly_white',
        width=1200,
        height=800,

        paper_bgcolor='white',
        plot_bgcolor='white',
        showlegend=False,

        margin=dict(
            t=120,
            b=150,
            l=30,
            r=30
        ),

        updatemenus=[
            dict(
                buttons=buttons,
                direction='down',
                active=0,
                x=1,
                y=1.13,
                xanchor='right',
                yanchor='top',
                showactive=True
            )
        ],

        uniformtext=dict(
            minsize=11,
            mode='hide'
        )
    )

    # Add source and methodology notes
    fig.add_annotation(
        x=0.5,
        y=-0.14,
        xref='paper',
        yref='paper',
        text=(
            'Source: U.S. Bureau of Labor Statistics, 2024 QCEW'
            '<br>Rectangle size represents annual average employment.'
            '<br>Employment shares are based on available county-level records.'
        ),
        showarrow=False,
        align='center',
        font=dict(size=12)
    )

    return fig


