# Rossmann Store Sales Analysis

This portfolio project investigates how store opening schedules, customer visits and promotions relate to retail sales. It follows the work from an Excel prototype through Python exploration, a reproducible DuckDB database and interactive reporting in Dash and Power BI. The intended audience is a retail operations or commercial analyst deciding which stores and periods merit investigation.

[GitHub repository](https://github.com/SamuelKakosa/Rossman-Sales-DP) · [Original Confluence proposal](https://samkakosa.atlassian.net/wiki/spaces/KAN/pages/1245185/Rossman-Sales-Project+Proposal) · [Rossmann competition data](https://www.kaggle.com/competitions/rossmann-store-sales/data)

## Findings

| Question | Finding |
| --- | --- |
| Which stores support a full-year comparison? | 935 of 1,115 stores had records for all of 2014. The other 180 shared a July–December gap. Closed records counted towards coverage. |
| What moved sales between June and July? | The complete-year cohort went from 22,063 to 25,233 open store-days (+14.4%). Total sales rose from 161.04 million to 173.89 million (+8.0%), while sales per open store-day fell from 7,299.27 to 6,891.48 (−5.6%). |
| Which stores repeatedly ranked low against their own type? | The July–December monitoring query flagged 96 stores across 5,607 eligible store-months. Store 543 ranked in the bottom decile in all six months and averaged 60.73% below its peer median. |
| Did higher promo-day sales coincide with more visits? | Store 468 recorded 33.72% higher mean sales and 14.46% higher mean customer visits on promo days across 49 matched month–weekday groups. The matched groups contained 110 promo days and 103 no-promo days. |
| Were zero-customer days concentrated in typically quiet stores? | Most affected stores had one such day. Store 28 had the most, with three consecutive open days recording zero sales and zero customers from 2 to 4 September 2014. Its median across positive-traffic days was 593 customers. The records alone do not explain the zeros. |

The 935-store cohort generated 2,005,894,733 in recorded 2014 sales and 223,713,516 customer visits across 283,948 open store-days. That works out to 7,064.30 sales per open store-day and 8.97 sales per visit. December led the cohort on both monthly total sales and sales per open store-day. Type `b` averaged 2,072.11 visits per open store-day and 5.09 sales per visit, while type `d` averaged 622.63 visits and 11.08 sales per visit. Type `b` had 16 stores in this cohort, so its group size matters when interpreting the comparison.

## 1. Excel prototype

The cleaning notebook generated a repeatable 2014 sample of ten stores using a fixed random seed, with store type and assortment joined by Store ID. The Excel work used the sample to compare open weekdays with and without promotions. PivotTables and charts showed average daily sales, average recorded customer visits and sales per customer. A Power Pivot DAX measure used total sales divided by total customers so each store, promo column and grand total used the appropriate denominator for its filter context.

The sample dashboard also used a weekday heatmap with a separate colour scale for each store, so the strongest days could be compared within each store. Promo and Store slicers let the user change the selection. The monthly line chart used fixed vertical bounds to keep the scale consistent across slicer selections. Gaps visible in the sample, including Stores 129 and 903, became the starting point for the full data coverage investigation.

[Excel workbooks and sample](https://github.com/SamuelKakosa/Rossman-Sales-DP/tree/main/data/samples)

## 2. Python preparation and exploratory analysis

`data_cleaning.ipynb` reads the labelled sales and store CSVs. It parses `Date`, preserves the mixed `StateHoliday` codes as strings, profiles missing values and checks duplicate store-date keys. It asserts Store ID uniqueness in the store dimension and checks that every sales Store ID exists in the store source. It exports `sales_cleaned.csv`, `stores_cleaned.csv` and the seeded Excel sample. The training fact has 1,017,209 recorded store-days from January 2013 to July 2015. The notebook identified missing competition metadata in the store file and retained it as missing.

`exploratory_analysis.ipynb` followed four lines of investigation.

1. **Promotion and weekday comparisons.** Filter to open Monday–Friday records in 2014, group by store, weekday and promo status, and calculate days, sales per day, visits per day and sales per customer. Use an ordered weekday category for observed rows and an explicit Monday–Friday index for a coverage version that exposes missing combinations.
2. **Coverage.** Count distinct recorded dates per store-month and divide by calendar days in the month. Use that heatmap to define the same 935 stores for the full-year seasonal analysis. The DuckDB fact retains the original store-days, including incomplete histories for other queries.
3. **Distributions and anomalies.** Use histograms, store-type box plots, red diamond outlier markers and transposed descriptive tables. Each observation in an open-day box plot represents one store on one day. For zero-customer records, compare each affected store's zeros and typical positive-day traffic with the median typical traffic of its store type.
4. **Seasonality and opening schedules.** Plot monthly total sales and sales per open store-day together. Compare June and July by weekday, using the number of recorded days, the number open and the percentage open. July had one more Tuesday, Wednesday and Thursday than June. Thursdays accounted for 1,426 additional open store-days, and Tuesdays and Wednesdays added 921 each, with small declines on the other days. The state-holiday flags helped identify dates with unusually low openings, including 9 and 19 June.

For the monthly growth comparison, total sales equal open store-days multiplied by sales per open store-day. The percentage changes combine as `(1 + open-day growth) × (1 + sales-per-day growth) − 1`. Adding the two growth rates gives a first-order approximation. Log growth makes the decomposition exactly additive when both monthly factors are positive.

The Plotly companion notebook produced interactive HTML and static PNGs for store-month coverage, daily customer counts by store type and monthly sales. Matplotlib and Seaborn were used for the static exploratory figures inside the main notebook.

[Cleaning notebook](https://github.com/SamuelKakosa/Rossman-Sales-DP/blob/main/notebooks/data_cleaning.ipynb) · [Exploratory notebook](https://github.com/SamuelKakosa/Rossman-Sales-DP/blob/main/notebooks/exploratory_analysis.ipynb) · [Plotly notebook](https://github.com/SamuelKakosa/Rossman-Sales-DP/blob/main/notebooks/rossmann_plotly_figures.ipynb) · [Exported figures](https://github.com/SamuelKakosa/Rossman-Sales-DP/tree/main/outputs/figures)

## 3. DuckDB and repeatable SQL analysis

`fact_sales` contains one recorded row per store and date, with sales, customers, opening status, promotion status and holiday flags. It joins to `dim_store` for store type, assortment and competition distance and to `dim_date` for calendar fields. The schema enforces the store-date key. The Python loader runs the SQL files, validates the candidate database and then makes it available to downstream reports.

| File or view | Responsibility |
| --- | --- |
| `01_create_schema.sql` | Define the tables, primary keys and foreign keys. |
| `02_load_data.py` | Load the CSVs, generate the calendar dimension, build views and run validation. |
| `03_create_views.sql` | Define store-month coverage and KPIs, peer benchmarks and matched promotion comparisons. |
| `04_validation.sql` | Check for empty tables, recorded activity on closed days and invalid state holiday codes. |
| `v_store_month` | Keep a row for each store and month, including months with zero recorded days. |
| `v_store_month_benchmark` | Calculate same-type monthly peer counts, peer medians and a lower-tail percentile. |
| `v_store_promo_month_weekday` | Summarise promo and no-promo trading days within the same store, month and weekday for fully recorded months. |

The SQL notebook uses these views for monthly sales, quarter-on-quarter growth, peer benchmarks, matched promotion comparisons, customer metrics by store type and persistent underperformance. It also exports a store-versus-peer trend and a sales-versus-traffic promotion scatter.

**Benchmark method.** Each eligible month needs full coverage, at least one open day and at least ten other stores of the same type. The peer median excludes the store under review. The lower-tail percentile ranks the store within the eligible type and month, with ties grouped. The July–December 2014 flag requires at least five eligible months and bottom-decile performance in at least three of them. The average peer gap gives each eligible month equal weight. This is the implemented rule. The original proposal described a possible consecutive-month rule.

**Promotion method.** Require at least two open dates with a promotion and two without one in a matched store–month–weekday group, and at least ten groups for a store. Average the daily mean for each promo status across eligible groups with equal group weights. Report the relative gap against the no-promo baseline and retain matched day counts. Holidays, promotion scheduling and other factors can still influence the observed gap.

[Database scripts](https://github.com/SamuelKakosa/Rossman-Sales-DP/tree/main/sql) · [SQL analysis notebook](https://github.com/SamuelKakosa/Rossman-Sales-DP/blob/main/notebooks/03_sql_analysis.ipynb)

## 4. Dash and Power BI

**Dash.** A local app reads the DuckDB views through a read-only connection. The store dropdown updates the peer trend, the highlighted store in the matched-promotion scatter and four metrics for peer gap, bottom-decile months, promo sales gap and promo visits gap. This makes it possible to follow up an outlier from the SQL notebook by choosing a store and checking both sides of its performance.

**Power BI.** Built a Sales Performance page with KPI cards, monthly sales per open store-day and store-type filtering. Built a Store Benchmarking page with eligible months, bottom-decile months and average peer gap. Used Power Query and the DuckDB ODBC driver to bring the benchmark view into Power BI, then used DAX measures to aggregate the store-month records in report filter context. The second report iteration also includes a Date page for calendar modelling practice. The repository includes flat, star and snowflake model exercises, report iterations and Power BI CSV extracts. Refreshing ODBC queries requires the Windows DuckDB driver and a database path accessible from Windows.

[Dash app](https://github.com/SamuelKakosa/Rossman-Sales-DP/tree/main/dashboards/dash) · [Power BI files](https://github.com/SamuelKakosa/Rossman-Sales-DP/tree/main/dashboards/power%20bi)

## KPI definitions

| KPI | Calculation |
| --- | --- |
| Open store-days | Count of records with an open flag. Ten stores open on the same date count as ten open store-days. |
| Sales per open store-day | Total sales divided by the number of open store-days in the selection. |
| Customer visits per open store-day | Total recorded visits divided by the number of open store-days. |
| Sales per customer | Total sales divided by total recorded customer visits. Per-day ratios used in the box plots are calculated on each individual open store-day with positive visits. |
| Recorded coverage | Distinct recorded dates divided by the number of calendar days in the store-month. |
| Peer gap | Store sales per open store-day divided by the same-type peer median, minus one. |
| Observed promo gap | Matched promo-day average divided by the matched no-promo average, minus one. |

Ratios with a zero denominator are undefined. Customer counts are visits recorded on store-days. The dataset has no individual customer IDs or costs, so it cannot measure unique shoppers or promotion profitability.

## Reproduce the project

1. Clone the GitHub repository and put `train.csv` and `store.csv` in `data/raw/`. The original inputs and rebuilt `.duckdb` database are ignored by Git. The public repository includes the Excel sample and reporting CSV extracts.
2. Create a Python 3.12 environment in the repo root and install the proposed dependencies. The published commit's root `requirements.txt` was empty when this write-up was prepared. Copy the accompanying `requirements.txt` into the repo root to use these commands.

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   jupyter lab
   ```

3. Run `notebooks/data_cleaning.ipynb`. Run the exploratory notebook after splitting `plt.show()metrics = [...]` onto two lines in the monthly Matplotlib cell. That joined line is a syntax error in the published notebook. The cell after it already recomputes the growth table and can be kept.
4. From the repo root with the same environment active, build the database and launch Dash.

   ```bash
   python sql/02_load_data.py
   python dashboards/dash/app.py
   ```

5. Open Dash at `http://127.0.0.1:8050`. Run `notebooks/03_sql_analysis.ipynb` to reproduce the queries. Use the Plotly companion and SQL notebook export cells to regenerate the figures. PNG export requires Kaleido and a working Chrome or Chromium installation. HTML export works without that browser dependency.

The root Python dependencies cover data preparation (`numpy`, `pandas`), exploratory plots (`matplotlib`, `seaborn`), interactive charts and PNG export (`plotly`, `kaleido`), database and dashboard code (`duckdb`, `dash`) and the notebook environment (`jupyterlab`). Excel, Power BI Desktop, the Windows ODBC driver and the browser for PNG export are installed separately. The Dash subdirectory has a smaller dependency file for running only the app.

## Boundaries and follow-up

- The results are historical and descriptive. The promo comparison controls for store, month and weekday, and its remaining differences should be treated as leads for investigation.
- Monitor sales per open store-day alongside total sales and open store-days. The June–July result shows how a change in trading opportunities can move totals in the opposite direction from daily sales.
- Review a store such as 543 with a manager before acting on its flag. Check reporting coverage, calendar effects and operational context, then monitor eligible months, peer gap and bottom-decile frequency.
- Review promotion scheduling and traffic together for a store such as 468. Track matched sample sizes, daily sales and visits. Add cost and margin data before evaluating any promotion's financial return.
- The completed analysis covered selected state holidays, opening patterns, store-type comparisons and descriptive promotions. A dedicated competition-distance study, a full assortment or school-holiday analysis, forecasting, and formal reviewer acceptance tests remain outside this completed work.
