from contextlib import closing
from pathlib import Path
import sys

from dash import Dash, Input, Output, dcc, html
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import qualitative

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from database import connect_database
from queries import GET_PPS_DATA


START, END = 2000, 2025
REGION_COLORS = {"West": "#3158D5", "North": "#8555C5", "East": "#007F79", "South": "#B66513"}
DEFAULT_COUNTRIES = ["Sweden", "Denmark", "Finland"]
DEFAULT_COLORS = {"Sweden": "#3158D5", "Denmark": "#B66513", "Finland": "#007F79"}
POSITIVE, NEGATIVE = "#007F79", "#B74966"
GRAPH_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
TREND_HEIGHT = 386


def load_data():
    with closing(connect_database()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute(GET_PPS_DATA)
        columns = [column[0] for column in cursor.description]
        data = pd.DataFrame(cursor.fetchall(), columns=columns)
    data = data.loc[data["year"].between(START, END)].copy()
    if data.empty:
        raise ValueError("MariaDB returned no PPS observations for 2000–2025.")
    data["pps_index"] = data["pps_index"].astype(float)
    return data


def country_changes(data):
    endpoints = data.pivot(index=["country_name", "region"], columns="year", values="pps_index")
    endpoints = endpoints.reindex(columns=[START, END]).dropna()
    return endpoints.assign(change=endpoints[END] - endpoints[START]).sort_values("change").reset_index()


def kpi_cards(regional, changes):
    means = regional.pivot(index="year", columns="region", values="pps_index")
    gap = means["West"] - means["East"]
    first, last = gap.loc[START], gap.loc[END]
    increase, decrease = changes.iloc[-1], changes.iloc[0]
    metrics = [
        ("East–West gap", f"{first:.1f}", "2000 · index points", ""),
        ("East–West gap", f"{last:.1f}", "2025 · index points", ""),
        ("Gap reduction", f"{first - last:.1f}", "2000–2025 · index points", "positive"),
        ("Biggest increase", f"{increase['change']:+.1f}", increase["country_name"] + " · index points", "positive"),
        ("Biggest decrease", f"{decrease['change']:+.1f}", decrease["country_name"] + " · index points", "negative"),
    ]
    return [
        html.Article([html.H2(label), html.Div(value, className="kpi-value"), html.P(detail)],
                     className=f"kpi {tone}")
        for label, value, detail, tone in metrics
    ]


def base_chart(height=TREND_HEIGHT):
    fig = go.Figure()
    fig.update_layout(
        template="plotly_white", height=height, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", size=13, color="#354462"),
        margin=dict(l=58, r=18, t=38, b=92), hoverlabel=dict(bgcolor="#15213e", font_color="white"),
        legend=dict(orientation="h", x=0, y=-0.19, yanchor="top", maxheight=58),
    )
    fig.update_xaxes(gridcolor="#E9EDF5", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#E9EDF5", zeroline=False, automargin=True)
    return fig


def empty_chart(message, height=TREND_HEIGHT):
    fig = base_chart(height)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.add_annotation(text=message, x=.5, y=.5, xref="paper", yref="paper", showarrow=False)
    return fig


def trend_chart(data, group_column, colors, years):
    if data.empty:
        return empty_chart("Select countries in the active regions to compare.")
    regional = group_column == "region"
    fig = base_chart()
    for name, color in colors.items():
        rows = data.loc[data[group_column] == name].sort_values("year")
        if rows.empty:
            continue
        if regional:
            details = rows["country_count"]
            detail_hover = "%{customdata} countries"
        else:
            details = rows["quality_flag"].fillna("").map(lambda flag: f"<br>Quality flag: {flag}" if flag else "")
            detail_hover = "%{customdata}"
        hover = "<b>%{fullData.name}</b><br>Year: %{x:d}<br>PPS index: %{y:.1f}"
        fig.add_scatter(
            name=name, x=rows["year"], y=rows["pps_index"], customdata=details,
            mode="lines+markers", line=dict(color=color, width=2.6), marker=dict(size=5),
            hovertemplate=hover + ("<br>" if regional else "") + detail_hover + "<extra></extra>",
        )
    fig.add_hline(y=100, line_dash="dot", line_color="#747E93", name="EU = 100", showlegend=True)
    fig.update_xaxes(range=[years[0] - .5, years[1] + .5],
                     tickmode="linear", tick0=years[0],
                     dtick=max(1, (years[1] - years[0] + 4) // 5),
                     tickformat="d", showgrid=False)
    fig.update_yaxes(title=dict(text="PPS index", standoff=10), tickformat="~g")
    return fig


def ranking_chart(changes):
    if changes.empty:
        return empty_chart("No countries have values for both endpoint years.")
    fig = base_chart(max(330, 32 * len(changes) + 72))
    fig.add_bar(
        x=changes["change"], y=changes["country_name"], orientation="h",
        marker_color=changes["change"].map(lambda value: POSITIVE if value >= 0 else NEGATIVE),
        customdata=changes[[START, END]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>2000: %{customdata[0]:.1f}<br>2025: %{customdata[1]:.1f}"
                      "<br>Change: %{x:+.1f} index points<extra></extra>",
    )
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    fig.update_xaxes(title="Change in index points", zeroline=True, zerolinecolor="#A6AFC0")
    fig.update_layout(margin=dict(l=118, r=24, t=12, b=56), bargap=.32)
    return fig


def details_table(changes):
    if changes.empty:
        return html.P("Select countries in the active regions to see their values.", className="empty")
    rows = [
        html.Tr([html.Th(country, scope="row"), html.Td(f"{first:.1f}"), html.Td(f"{last:.1f}"),
                 html.Td(f"{change:+.1f}", className="positive" if change >= 0 else "negative")])
        for country, first, last, change in changes[["country_name", START, END, "change"]].itertuples(index=False, name=None)
    ]
    return html.Table([
        html.Thead(html.Tr([html.Th(label, scope="col") for label in ("Country", "2000", "2025", "Change")])),
        html.Tbody(rows),
    ])


def chart_panel(title, description, graph_id, *, trend=False):
    return html.Section([
        html.Div([html.H2(title), html.P(description)], className="panel-heading"),
        dcc.Graph(id=graph_id, config=GRAPH_CONFIG, responsive=True,
                  className="chart trend-chart" if trend else "chart ranking-chart",
                  style={"height": f"{TREND_HEIGHT}px"} if trend else {}),
    ], className="panel")


def create_app(data):
    regional = data.groupby(["region", "year"], as_index=False).agg(
        pps_index=("pps_index", "mean"), country_count=("country_name", "nunique")
    )
    changes = country_changes(data)
    countries = sorted(data["country_name"].unique())
    country_colors = {
        country: DEFAULT_COLORS.get(country, qualitative.Dark24[index % len(qualitative.Dark24)])
        for index, country in enumerate(countries)
    }

    app = Dash(__name__, title="EuroMetrics 2.0", assets_folder=str(Path(__file__).with_name("assets")))
    filters = html.Aside([
        html.Div([html.H2("Filters"), html.P("Choose the data shown in the charts.")], className="panel-heading"),
        html.Div([
            html.Label("Regions", htmlFor="regions"),
            dcc.Dropdown(list(REGION_COLORS), list(REGION_COLORS), id="regions", multi=True,
                         placeholder="All regions"),
        ], className="filter"),
        html.Div([
            html.Label("Compare countries", htmlFor="countries"),
            dcc.Dropdown(countries, DEFAULT_COUNTRIES, id="countries", multi=True,
                         placeholder="Choose countries"),
        ], className="filter"),
        html.Div([
            html.Label("Year range", id="years-label"),
            dcc.RangeSlider(START, END, 1, value=[START, END], id="years", allowCross=False,
                            marks={year: str(year) for year in (START, 2010, END)},
                            tooltip={"placement": "bottom", "always_visible": False}),
            html.P("Applies to the trend charts.", className="filter-note"),
        ], className="filter year-filter"),
    ], className="panel filters", **{"aria-label": "Dashboard filters"})

    app.layout = html.Div([
        html.Header([
            html.Div([
                html.Div([
                    html.Img(src=app.get_asset_url("eu-flag.svg"), alt="European Union flag", className="eu-flag"),
                    html.Div([
                        html.H1("EuroMetrics 2.0"),
                        html.P("European Economic Dashboard", className="hero-label"),
                    ]),
                ], className="brand"),
                html.Div([
                    html.P("GDP per capita in purchasing power standards (PPS)"),
                    html.P("EU-27 = 100 \u00b7 2000\u20132025", className="hero-period"),
                ], className="hero-meta"),
            ], className="shell hero-content"),
        ], className="hero"),
        html.Div([
            filters,
            html.Main([
                html.Section([
                    html.Div([html.H2("EU overview"), html.P("All countries \u00b7 2000 and 2025")],
                             className="section-heading"),
                    html.Div(kpi_cards(regional, changes), className="kpi-grid"),
                ]),
                html.Div([
                    chart_panel("Regional development", "Annual PPS average \u00b7 equal weight per country",
                                "regional-chart", trend=True),
                    chart_panel("Country comparison", "Annual PPS index \u00b7 use the legend to toggle countries",
                                "country-chart", trend=True),
                ], className="trend-grid"),
                html.Div([
                    chart_panel("Country ranking", "Change from 2000 to 2025 \u00b7 largest declines first", "ranking-chart"),
                    html.Section([
                        html.Div([html.H2("Selected countries"), html.P("PPS values and change in index points")],
                                 className="panel-heading"),
                        html.Div(id="country-details", className="table-wrap"),
                    ], className="panel"),
                ], className="ranking-grid"),
                html.Footer("Source: Eurostat \u00b7 GDP per capita in PPS \u00b7 MariaDB indicator 1", className="footer"),
            ], className="main"),
        ], className="shell dashboard-layout"),
    ])

    @app.callback(
        Output("regional-chart", "figure"), Output("country-chart", "figure"),
        Output("ranking-chart", "figure"), Output("ranking-chart", "style"),
        Output("country-details", "children"),
        Input("regions", "value"), Input("countries", "value"), Input("years", "value"),
    )
    def update_dashboard(regions, selected_countries, years):
        regions = regions or list(REGION_COLORS)
        selected_countries = selected_countries or []
        regional_trends = regional.loc[regional["region"].isin(regions) & regional["year"].between(*years)]
        country_trends = data.loc[
            data["region"].isin(regions) & data["country_name"].isin(selected_countries) & data["year"].between(*years)
        ]
        ranked = changes.loc[changes["region"].isin(regions)]
        selected = ranked.loc[ranked["country_name"].isin(selected_countries)]
        ranking = ranking_chart(ranked)
        return (
            trend_chart(regional_trends, "region", REGION_COLORS, years),
            trend_chart(country_trends, "country_name", {name: country_colors[name] for name in selected_countries}, years),
            ranking,
            {"height": f"{ranking.layout.height}px"},
            details_table(selected),
        )

    return app


if __name__ == "__main__":
    create_app(load_data()).run(host="127.0.0.1", port=8050, debug=False)
