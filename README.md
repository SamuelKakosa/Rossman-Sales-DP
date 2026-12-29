# Rossmann Store Sales Analysis

I analysed **1,017,209 daily records across 1,115 stores** to understand how opening schedules, promotions and customer visits relate to sales. I cleaned the source data in Python, tested the metrics on a ten-store Excel sample, built a DuckDB database and presented the results in Dash, Plotly and Power BI.

[Rossmann Store Sales dataset](https://www.kaggle.com/competitions/rossmann-store-sales/data)

## 1. Data cleaning in Python

I profiled the two source CSVs, parsed dates and kept the mixed `StateHoliday` codes as strings. I checked that each store-date pair was unique and that every sales row matched exactly one store in the store file. I kept missing competition information as missing so it would remain visible in later analysis.

The cleaning notebook exports `sales_cleaned.csv`, `stores_cleaned.csv` and a reproducible 2014 sample of ten stores. The sample includes store type and assortment, joined by Store ID. The full sales data covers January 2013 to July 2015.

[Data cleaning notebook](notebooks/data_cleaning.ipynb)

## 2. Sample testing in Excel

I used PivotTables, Power Pivot measures and slicers to check the metrics on the ten-store sample before running the full analysis. The sales-per-customer DAX measure divides total sales by total visits in the current selection, so it works for individual stores, promo groups and the grand total.

### Sales and holiday dashboard

![Excel dashboard showing school holiday versus non-holiday sales, quarterly sales by store and the daily January sales trend](docs/screenshots/excel-sales-and-holidays.webp)

This dashboard compares sales on school holidays with other days and shows how each sampled store contributed to January and quarterly totals. Gaps for stores such as 129 and 903 prompted a check of record coverage before comparing periods.

### Promotions and weekday dashboard

![Excel dashboard comparing promo and no-promo sales, sales per customer and traffic, with a weekday heatmap and store and promo slicers](docs/screenshots/excel-promotions-and-weekdays.webp)

I compared open weekdays with and without promotions using average daily sales, average visits and sales per customer. The heatmap uses a separate colour scale for each store so its strongest weekdays stand out. The monthly chart keeps the same vertical scale as the selection changes.

[Excel workbooks and sample](data/samples)

### Full-data checks in Python

I counted the distinct recorded dates in each store-month and compared that count with the number of calendar days. This separated dates marked closed from dates with no record. **935 stores had complete 2014 coverage.** The remaining 180 shared a July–December gap. I kept those stores in the full dataset and used the 935-store cohort for full-year comparisons.

I also extended the weekday and promotion comparison in pandas and looked at distributions by store type with Matplotlib and Seaborn. Investigating zero-customer outliers showed that most affected stores had one such day. Store 28 had three consecutive days marked open with zero sales and visits, even though its median on positive-traffic days was 593 visits.

[Exploratory analysis notebook](notebooks/exploratory_analysis.ipynb)

## 3. Database building and SQL querying

I built a DuckDB star schema with one recorded store-date per row in `fact_sales`, joined to `dim_store` for store attributes and `dim_date` for calendar fields. The loader enforces the keys and checks for empty tables, sales or visits on closed days, and invalid state holiday codes before moving the validated database into place.

| SQL view | Grain | What it provides |
| --- | --- | --- |
| `v_store_month` | Store × month | Record coverage, open store-days, sales and customer KPIs. Months with no records stay visible. |
| `v_store_month_benchmark` | Eligible store × month | Same-type peer median, peer count and a ranking that groups ties. |
| `v_store_promo_month_weekday` | Store × month × weekday | Promo and no-promo trading-day metrics and counts for fully recorded store-months. |

The SQL notebook uses these views for monthly and quarterly reporting, customer analysis by store type, peer benchmarking and promotion comparisons.

| Question | Result |
| --- | --- |
| Why did sales rise from June to July 2014? | Total sales rose **8.0%** as open store-days rose **14.4%**, from 22,063 to 25,233. Sales per open store-day fell **5.6%**. Thursdays contributed the largest increase in open store-days, followed by Tuesdays and Wednesdays. |
| Which stores consistently ranked low among their peers? | **96 stores** were flagged across 5,607 eligible July–December store-months. Store 543 ranked in the bottom decile for all six months and averaged **60.73% below** its same-type peer median. |
| Did higher promo-day sales coincide with higher traffic? | Store 468 averaged **33.72% higher daily sales** and **14.46% more daily visits** on promo days across 49 matched month–weekday groups. Those groups contained 110 promo days and 103 no-promo days. |

**Benchmark rules.** A store-month needs complete coverage, at least one trading day and at least ten other stores of the same type. The peer median excludes the store being assessed. The July–December flag requires at least five eligible months and a bottom-decile ranking in at least three of them.

**Promotion rules.** I matched open promo and no-promo days within the same store, month and weekday. A group needs at least two trading days with each promo status, and a store needs at least ten matched groups. Each group contributes equally to the store average. The calculated gap describes the observed difference. Promotions, holidays and other scheduling factors can overlap.

[SQL schema, loader and views](sql) · [SQL analysis notebook](notebooks/03_sql_analysis.ipynb)

## 4. Dash, Plotly and Power BI dashboards

### Dash store performance app

![Dash app with Store 543 selected, showing its six bottom-decile months, peer comparison trend and highlighted point on the promo sales and traffic scatter](docs/screenshots/dash-store-performance.webp)

The app reads the DuckDB views and updates both charts and four KPI cards when a store is selected. For Store 543, the left panel shows the persistent gap against other type `c` stores. The right panel places its promo-day sales and traffic gaps in the context of other stores.

[Dash application and setup](dashboards/dash)

### Plotly interactive figures

![Plotly charts showing 2014 monthly total sales and sales per open store-day for stores with complete coverage](outputs/figures/monthly_sales_and_sales_per_open_day_2014.png)

I exported interactive HTML and static PNGs for the store-month coverage heatmap, daily customer counts by store type and monthly sales. The SQL notebook also exports the peer trend and promotion scatter. The monthly figure shows when total sales and sales per open store-day moved in different directions. December led the 2014 cohort on both measures.

[Plotly notebook](notebooks/rossmann_plotly_figures.ipynb) · [HTML and PNG exports](outputs/figures)

### Power BI sales performance report

![Power BI Sales Performance page showing 2,005,894,733 in sales, 283,948 open store-days, 7,064.30 sales per open store-day, 8.97 sales per customer and the monthly trend](docs/screenshots/power-bi-sales-performance.webp)

I built a Sales Performance page with KPI cards, a monthly trend and a store-type filter. The Store Benchmarking page shows eligible months, bottom-decile months and the average peer gap. I used Power Query and DuckDB ODBC to bring in the benchmark view and used DAX measures to update results in report filter context. The repository also includes flat, star and snowflake modelling exercises and a calendar modelling page in the second report iteration.

#### Store Benchmarking

![Power BI Store Benchmarking page showing 96 flagged stores and Store 543’s sales per open day against its peer median](docs/screenshots/power-bi-store-benchmarking.webp)

#### Calendar and year-to-date sales

![Power BI Date page showing a quarterly sales chart and a table of monthly and year-to-date sales for 2014](docs/screenshots/power-bi-calendar-and-ytd-sales.webp)

[Power BI reports](dashboards/power%20bi)

## KPI definitions

| KPI | Calculation |
| --- | --- |
| Open store-days | Count of records with an open flag. Ten stores open on one date count as ten open store-days. |
| Sales or customer visits per open store-day | Total sales or recorded visits divided by the number of open store-days in the selection. |
| Sales per customer | Total sales divided by total recorded visits. The exploratory box plots calculate this ratio for each open store-day with positive visits. |
| Store-month coverage | Distinct recorded dates divided by calendar days in the month. |
| Peer gap | Store sales per open store-day divided by the same-type peer median, minus one. |
| Observed promo gap | Matched promo-day average divided by the matched no-promo average, minus one. |

Ratios with zero denominators are undefined. Customer counts record visits, and the source has no individual customer IDs or margin data. The promotion comparisons describe observed associations.

## Reproduce the project

1. Clone the repository and put the Kaggle `train.csv` and `store.csv` files in `data/raw/`.
2. From the repository root, create a Python 3.12 environment and open JupyterLab.

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   jupyter lab
   ```

3. Run `notebooks/data_cleaning.ipynb` to create the cleaned CSVs. To rerun the published exploratory notebook, split `plt.show()metrics = [...]` into separate lines in the monthly Matplotlib cell.
4. With the environment active, build the database and run the Dash app.

   ```bash
   python sql/02_load_data.py
   python dashboards/dash/app.py
   ```

5. Open [Dash locally](http://127.0.0.1:8050). Run `notebooks/03_sql_analysis.ipynb` and `notebooks/rossmann_plotly_figures.ipynb` to regenerate the charts.

Plotly PNG export requires Chrome or Chromium alongside Kaleido. Refreshing DuckDB-backed Power BI queries requires the Windows DuckDB ODBC driver and a database file accessible from Windows.
