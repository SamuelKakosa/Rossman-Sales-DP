"""Explore Rossmann's 2014 store performance from the existing DuckDB views."""

import argparse
from pathlib import Path

from dash import Dash, Input, Output, dcc, html
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


APP_DIR = Path(__file__).resolve().parent
DEFAULT_DATABASE = APP_DIR.parents[1] / "data" / "rossmann.duckdb"
YEAR = 2014
MINIMUM_PEERS = 10
MONITORING_MONTHS = 6
DEFAULT_STORE = 543
INK = "#192d2c"
MUTED = "#536663"
TEAL = "#17685a"
GRID = "#e6ece8"
TYPE_COLOURS = {"a": "#385a90", "b": "#b66a39", "c": "#805caa", "d": "#2b8b74"}
GRAPH_CONFIG = {"displaylogo": False, "scrollZoom": False, "responsive": True}

PEER_SQL = """
    SELECT
        m.store_id, m.month_start, b.peer_count, b.low_end_percentile,
        b.sales_per_open_day, b.peer_median_sales_per_open_day,
        100 * (b.sales_per_open_day / nullif(b.peer_median_sales_per_open_day, 0) - 1)
            AS gap_to_peer_pct
    FROM v_store_month m
    LEFT JOIN v_store_month_benchmark b
        ON m.store_id = b.store_id AND m.month_start = b.month_start
        AND b.peer_count >= ?
    WHERE m.calendar_year = ? AND month(m.month_start) BETWEEN 7 AND 12
    ORDER BY m.store_id, m.month_start
"""

PROMO_SQL = """
    WITH matched AS (
        SELECT *
        FROM v_store_promo_month_weekday
        WHERE year(month_start) = ? AND promo_days >= 2 AND no_promo_days >= 2
    )
    SELECT
        m.store_id, s.store_type, count(*) AS matched_month_weekdays,
        sum(m.promo_days)::BIGINT AS promo_days,
        sum(m.no_promo_days)::BIGINT AS no_promo_days,
        round(100 * (avg(m.promo_sales_per_day)
            / nullif(avg(m.no_promo_sales_per_day), 0) - 1), 2)
            AS observed_sales_gap_pct,
        round(100 * (avg(m.promo_customers_per_day)
            / nullif(avg(m.no_promo_customers_per_day), 0) - 1), 2)
            AS observed_customer_gap_pct
    FROM matched m
    JOIN dim_store s USING (store_id)
    GROUP BY m.store_id, s.store_type
    HAVING count(*) >= 10
    ORDER BY m.store_id
"""


def read_dashboard_data(database_path):
    """Load one read-only snapshot using the same eligibility rules as the notebook."""
    if not database_path.is_file():
        raise FileNotFoundError(
            f"Rossmann database not found at {database_path}. "
            "Use the populated database from the SQL starter or pass --database PATH."
        )
    with duckdb.connect(str(database_path), read_only=True) as connection:
        stores = connection.execute(
            "SELECT store_id, store_type FROM dim_store ORDER BY store_id"
        ).df()
        peers = connection.execute(PEER_SQL, [MINIMUM_PEERS, YEAR]).df()
        promotions = connection.execute(PROMO_SQL, [YEAR]).df()
    if stores.empty:
        raise ValueError("The Rossmann database has no stores.")
    return stores, peers, promotions


def style_chart(figure, *, left=64, bottom=54):
    figure.update_layout(
        template="plotly_white",
        autosize=True,
        font={"family": "Inter, system-ui, sans-serif", "size": 12, "color": MUTED},
        margin={"l": left, "r": 20, "t": 52, "b": bottom},
        legend={"orientation": "h", "x": 0, "y": 1.10},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
    )
    figure.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True)
    figure.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    return figure


def peer_figure(trend, store_id, store_type):
    figure = go.Figure()
    figure.add_scatter(
        x=trend["month_start"],
        y=trend["sales_per_open_day"],
        name=f"Store {store_id}",
        mode="lines+markers",
        line={"color": INK, "width": 3},
        marker={"size": 8},
        customdata=trend[["gap_to_peer_pct"]],
        hovertemplate="%{y:,.0f} sales / open day<br>Peer gap: %{customdata[0]:+.1f}%"
                      "<extra>%{fullData.name}</extra>",
        connectgaps=False,
    )
    figure.add_scatter(
        x=trend["month_start"],
        y=trend["peer_median_sales_per_open_day"],
        name=f"Type {store_type} peer median",
        mode="lines+markers",
        line={"color": TEAL, "width": 2.5, "dash": "dash"},
        marker={"size": 7},
        customdata=trend[["peer_count"]],
        hovertemplate="%{y:,.0f} sales / open day<br>%{customdata[0]:,.0f} peers"
                      "<extra>%{fullData.name}</extra>",
        connectgaps=False,
    )
    figure.update_layout(hovermode="x unified")
    figure.update_xaxes(
        tick0=f"{YEAR}-07-01", dtick="M1", tickformat="%b",
        range=[f"{YEAR}-06-25", f"{YEAR}-12-07"],
    )
    figure.update_yaxes(title="Sales per open store-day", rangemode="tozero", tickformat=",.0f")
    if trend["sales_per_open_day"].isna().all():
        figure.add_annotation(
            x=0.5, y=0.55, xref="paper", yref="paper", showarrow=False,
            text="No eligible peer comparisons<br>from July to December.",
            font={"color": MUTED, "size": 14},
        )
    return style_chart(figure)


def promotion_figure(base_figure, selected_promotion, store_id):
    figure = go.Figure(base_figure)
    if not selected_promotion.empty:
        figure.add_scatter(
            x=selected_promotion["observed_customer_gap_pct"],
            y=selected_promotion["observed_sales_gap_pct"],
            mode="markers", showlegend=False,
            customdata=selected_promotion[["matched_month_weekdays", "promo_days", "no_promo_days"]],
            marker={"size": 15, "color": "rgba(255,255,255,0)",
                    "line": {"color": INK, "width": 2.5}},
            hovertemplate=f"<b>Store {store_id}</b><br>Visits: %{{x:+.1f}}%<br>"
                          "Sales: %{y:+.1f}%<br>Matched groups: %{customdata[0]}"
                          "<br>Promo days: %{customdata[1]}<br>No-promo days: %{customdata[2]}"
                          "<extra></extra>",
        )
    return figure


def promo_background(promotions):
    figure = px.scatter(
        promotions,
        x="observed_customer_gap_pct",
        y="observed_sales_gap_pct",
        color="store_type",
        hover_name=promotions["store_id"].map(lambda store_id: f"Store {store_id}"),
        hover_data={
            "observed_customer_gap_pct": ":+.1f",
            "observed_sales_gap_pct": ":+.1f",
            "matched_month_weekdays": True,
            "promo_days": True,
            "no_promo_days": True,
            "store_type": False,
        },
        labels={
            "observed_customer_gap_pct": "Customer visits gap",
            "observed_sales_gap_pct": "Sales gap",
            "matched_month_weekdays": "Matched groups",
            "promo_days": "Promo days",
            "no_promo_days": "No-promo days",
            "store_type": "Store type",
        },
        category_orders={"store_type": ["a", "b", "c", "d"]},
        color_discrete_map=TYPE_COLOURS,
        opacity=0.5,
    )
    figure.update_traces(marker={"size": 6})
    figure.add_hline(y=0, line_color="#aabbb6", line_dash="dot", line_width=1)
    figure.add_vline(x=0, line_color="#aabbb6", line_dash="dot", line_width=1)
    figure.update_xaxes(title="Customer visits per open day", ticksuffix="%")
    figure.update_yaxes(title="Sales per open day", ticksuffix="%")
    return style_chart(figure, left=68)


def metric(label, value, detail):
    return html.Div(
        [html.Div(label, className="metric-label"),
         html.Div(value, className="metric-value"),
         html.Div(detail, className="metric-detail")],
        className="metric",
    )


def format_pct(value):
    return f"{value:+.1f}%" if pd.notna(value) else "—"


def summary_cards(trend, selected_promotion):
    eligible = trend.loc[trend["peer_count"].notna()]
    latest = eligible.tail(1)
    if latest.empty:
        peer_gap, peer_detail = "—", "No eligible month"
    else:
        row = latest.iloc[0]
        peer_gap = format_pct(row["gap_to_peer_pct"])
        peer_detail = row["month_start"].strftime("%b %Y") + " · vs peer median"

    bottom_months = eligible["low_end_percentile"].le(0.10).sum()
    if selected_promotion.empty:
        sales_gap, visit_gap, promo_detail = "—", "—", "Fewer than 10 matched groups"
    else:
        row = selected_promotion.iloc[0]
        sales_gap = format_pct(row["observed_sales_gap_pct"])
        visit_gap = format_pct(row["observed_customer_gap_pct"])
        promo_detail = f"{row['matched_month_weekdays']} matched month–weekday groups"

    return [
        metric("Latest peer gap", peer_gap, peer_detail),
        metric("Bottom-decile months", f"{bottom_months} / {len(eligible)}" if len(eligible) else "—",
               f"{len(eligible)} of {MONITORING_MONTHS} months eligible · Jul–Dec"),
        metric("Promo sales gap", sales_gap, promo_detail),
        metric("Promo visits gap", visit_gap, promo_detail),
    ]


def create_app(database_path=DEFAULT_DATABASE):
    stores, peers, promotions = read_dashboard_data(Path(database_path).expanduser().resolve())
    store_types = stores.set_index("store_id")["store_type"].to_dict()
    initial_store = DEFAULT_STORE if DEFAULT_STORE in store_types else next(iter(store_types))
    background = promo_background(promotions)

    app = Dash(__name__, assets_folder=str(APP_DIR / "assets"), title="Rossmann | Store performance")

    def store_view(store_id):
        store_type = store_types[store_id]
        trend = peers.loc[peers["store_id"].eq(store_id)]
        selected_promotion = promotions.loc[promotions["store_id"].eq(store_id)]
        return (
            summary_cards(trend, selected_promotion),
            peer_figure(trend, store_id, store_type),
            promotion_figure(background, selected_promotion, store_id),
        )

    initial_cards, initial_peer, initial_promo = store_view(initial_store)
    app.layout = html.Main([
        html.Header([
            html.Div([
                html.P("Rossmann Store Sales", className="project-name"),
                html.H1("Store performance"),
            ]),
            html.Div(str(YEAR), className="report-year", **{"aria-label": f"Reporting year {YEAR}"}),
        ], className="header"),
        html.Div([
            html.Div([
                html.Label("Store", htmlFor="store-selector"),
                dcc.Dropdown(
                    id="store-selector",
                    options=[
                        {"label": f"Store {store_id}  ·  Type {store_type}", "value": store_id}
                        for store_id, store_type in store_types.items()
                    ],
                    value=initial_store, clearable=False, searchable=True,
                    className="store-selector",
                ),
            ], className="selector-field"),
        ], className="control-bar"),
        html.Section(initial_cards, id="store-summary", className="metric-grid",
                     **{"aria-label": "Selected store metrics", "aria-live": "polite"}),
        html.Div([
            html.Section([
                html.Div([
                    html.H2("Store vs peers"),
                    html.P("July–December · other stores of the same type"),
                ], className="panel-title"),
                html.Div(dcc.Graph(id="peer-trend", figure=initial_peer, config=GRAPH_CONFIG,
                                   responsive=True, style={"height": "100%"}), className="chart"),
                html.P("Each comparison uses a complete month and at least 10 peers.", className="panel-note"),
            ], className="panel"),
            html.Section([
                html.Div([
                    html.H2("Promo sales and traffic"),
                    html.P("January–December · one dot per store"),
                ], className="panel-title"),
                html.Div(dcc.Graph(id="promo-scatter", figure=initial_promo, config=GRAPH_CONFIG,
                                   responsive=True, style={"height": "100%"}), className="chart"),
                html.P("The ring marks the selected store. Gaps compare promo and no-promo open days within the same month and weekday.",
                       className="panel-note"),
            ], className="panel"),
        ], className="chart-grid"),
    ], className="dashboard")

    @app.callback(
        Output("store-summary", "children"),
        Output("peer-trend", "figure"),
        Output("promo-scatter", "figure"),
        Input("store-selector", "value"),
    )
    def update_store(store_id):
        selected = store_id if store_id in store_types else initial_store
        return store_view(selected)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()
    app = create_app(args.database)
    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
