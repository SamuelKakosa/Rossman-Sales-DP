# Rossmann Dash app

A dashboard for exploring store performance and promotion comparisons in 2014. The store selector drives the peer trend, the highlighted dot in the promo scatter and the four metrics.

## Run it

Extract the app into your existing Rossmann project. The app expects the populated `data/rossmann.duckdb` from the SQL starter, or a database built with the same three views. From your project root:

```bash
source ~/analytics-venv/bin/activate
python -m pip install -r dashboards/rossmann_dash/requirements.txt
python dashboards/rossmann_dash/app.py
```

Open [http://127.0.0.1:8050](http://127.0.0.1:8050) and keep the terminal open. Press Ctrl+C to stop the app. Use `--database /path/to/rossmann.duckdb` for a database in another location or `--port 8051` for another local port.

## Read the code

1. `read_dashboard_data()` opens DuckDB read-only and loads the stores, peer metrics and matched promo comparisons. Restart the app after rebuilding the database to pick up fresh data.
2. `app.layout` defines the selector, metric cards and the two Plotly graph components.
3. `update_store()` is the Dash callback. The dropdown value goes in, and the labels, cards and figures come out. Try choosing Store 468 and look for the ring around its scatter point.
4. `assets/rossmann.css` controls the layout and styling. The charts stack on narrower screens.

The peer median uses other stores of the same type in the selected month. Eligible months have complete records, an open day and at least 10 peers. Promo gaps are observed differences on matched open weekdays, with at least two days in each promo group and ten qualifying month–weekday groups per store. The group averages are equally weighted.
