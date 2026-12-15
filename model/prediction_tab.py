
from dash import html, dcc, Input, Output
from model.predict import predict_weekly_wage, model

# Retrieve valid categories from the trained pipeline
encoder = model.named_steps[
    "preprocessor"
].named_transformers_["categorical"]

industries = encoder.categories_[0]
states = encoder.categories_[1]

# State FIPS codes and names
state_names = {
    "01": "Alabama", "02": "Alaska",
    "04": "Arizona", "05": "Arkansas",
    "06": "California", "08": "Colorado",
    "09": "Connecticut", "10": "Delaware",
    "11": "District of Columbia", "12": "Florida",
    "13": "Georgia", "15": "Hawaii",
    "16": "Idaho", "17": "Illinois",
    "18": "Indiana", "19": "Iowa",
    "20": "Kansas", "21": "Kentucky",
    "22": "Louisiana", "23": "Maine",
    "24": "Maryland", "25": "Massachusetts",
    "26": "Michigan", "27": "Minnesota",
    "28": "Mississippi", "29": "Missouri",
    "30": "Montana", "31": "Nebraska",
    "32": "Nevada", "33": "New Hampshire",
    "34": "New Jersey", "35": "New Mexico",
    "36": "New York", "37": "North Carolina",
    "38": "North Dakota", "39": "Ohio",
    "40": "Oklahoma", "41": "Oregon",
    "42": "Pennsylvania", "44": "Rhode Island",
    "45": "South Carolina", "46": "South Dakota",
    "47": "Tennessee", "48": "Texas",
    "49": "Utah", "50": "Vermont",
    "51": "Virginia", "53": "Washington",
    "54": "West Virginia", "55": "Wisconsin",
    "56": "Wyoming"
}


def make_prediction_layout():

    return html.Div([

        html.H2("County-Level Weekly Wage Prediction"),

        html.P(
            "Estimate average weekly wages using industry, "
            "state, establishment size and employment scale."
        ),

        html.Div([

            html.Div([
                html.Label("Industry sector"),
                dcc.Dropdown(
                    id="m4-pred-industry",
                    options=[
                        {"label": str(i), "value": str(i)}
                        for i in industries
                    ],
                    value="Manufacturing",
                    clearable=False
                )
            ]),

            html.Div([
                html.Label("State"),
                dcc.Dropdown(
                    id="m4-pred-state",
                    options=[
                        {"label": state_names[str(s)],
                         "value": str(s)}
                        for s in states
                    ],
                    value="26",
                    clearable=False
                )
            ]),

            html.Div([
                html.Label("Workers per establishment"),
                dcc.Input(
                    id="m4-pred-workers",
                    type="number",
                    value=50,
                    min=0.5,
                    max=420.166667,
                    debounce=True,
                    style={"width": "100%"}
                )
            ]),

            html.Div([
                html.Label("County-sector employment"),
                dcc.Input(
                    id="m4-pred-employment",
                    type="number",
                    value=10000,
                    min=3,
                    max=818122,
                    step=1,
                    debounce=True,
                    style={"width": "100%"}
                )
            ])

        ], style={
            "display": "grid",
            "gridTemplateColumns":
                "repeat(auto-fit, minmax(240px, 1fr))",
            "gap": "20px"
        }),

        html.Hr(),

        html.Div(id="m4-pred-result"),

        html.Hr(),

        html.H3("Model Performance"),

        html.Table([
            html.Thead(html.Tr([
                html.Th("Model"),
                html.Th("RMSE ($)"),
                html.Th("MAE ($)"),
                html.Th("R²")
            ])),
            html.Tbody([
                html.Tr([
                    html.Td("Ridge Regression"),
                    html.Td("373.87"),
                    html.Td("197.69"),
                    html.Td("0.5059")
                ]),
                html.Tr([
                    html.Td("Random Forest"),
                    html.Td("315.73"),
                    html.Td("165.10"),
                    html.Td("0.6476")
                ]),
                html.Tr([
                    html.Td("Gradient Boosting (Selected)"),
                    html.Td("295.71"),
                    html.Td("158.07"),
                    html.Td("0.6909")
                ], style={"fontWeight": "bold"})
            ])
        ], style={
            "width": "100%",
            "textAlign": "left",
            "lineHeight": "2"
        }),

        html.P(
            "Gradient Boosting achieved the lowest RMSE "
            "and MAE and the highest R². Its RMSE was "
            "20.91% lower than Ridge Regression."
        ),

        html.Small(
            "Test-set comparison was exploratory because "
            "Gradient Boosting was added after the initial "
            "evaluation. Predictions are county-sector "
            "estimates, not individual salaries. "
            "Input limits reflect observed dataset ranges "
            "and do not guarantee reliable predictions "
            "for every combination."
        ),

        html.P(
            "Source: BLS QCEW, 2024 annual data.",
            style={"fontSize": "12px", "opacity": 0.8}
        )

    ], style={"padding": "20px"})


def register_prediction_callbacks(app):

    @app.callback(
        Output("m4-pred-result", "children"),
        Input("m4-pred-industry", "value"),
        Input("m4-pred-state", "value"),
        Input("m4-pred-workers", "value"),
        Input("m4-pred-employment", "value")
    )
    def update_prediction(industry, state, workers, employment):

        if any(v is None for v in [
            industry, state, workers, employment
        ]):
            return html.P("Please complete all inputs.")

        if not (0.5 <= workers <= 420.166667):
            return html.P(
                "Workers per establishment must be "
                "between 0.5 and 420.17."
            )

        if not (3 <= employment <= 818122):
            return html.P(
                "Employment must be between 3 and 818,122."
            )

        if not float(employment).is_integer():
            return html.P(
                "Employment must be a whole number."
            )

        try:
            result = predict_weekly_wage(
                industry, state, workers, employment
            )

            difference = result["percentage_difference"]

            return html.Div([

                html.Div([
                    html.Div([
                        html.P("Predicted weekly wage"),
                        html.H2(
                            f"${result['predicted_wage']:,.2f}",
                            style={"color": "#0072B2"}
                        )
                    ]),

                    html.Div([
                        html.P("Sector median weekly wage"),
                        html.H2(
                            f"${result['sector_median']:,.2f}"
                        )
                    ]),

                    html.Div([
                        html.P("Difference from sector median"),
                        html.H2(f"{difference:+.2f}%"),
                        html.P(
                            f"${result['difference']:+,.2f} per week"
                        )
                    ])

                ], style={
                    "display": "grid",
                    "gridTemplateColumns":
                        "repeat(auto-fit, minmax(200px, 1fr))",
                    "gap": "20px"
                })

            ])

        except (ValueError, TypeError) as error:
            return html.P(str(error))
