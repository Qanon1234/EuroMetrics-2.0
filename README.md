# EuroMetrics 2.0

## Project Overview

EuroMetrics is an economic data analysis project exploring the relative economic development of 27 EU countries between 2000 and 2025.

The project covers the entire data pipeline, from data collection through an API to database storage, statistical analysis and interactive visualizations.

## Research Questions

1. Has the economic gap between Eastern and Western Europe narrowed since 2000?
2. Which EU countries have lost the most relative economic position since 2000, and how has Sweden performed?

## Technologies

- Python
- SQL
- MariaDB
- Pandas
- Plotly
- Jupyter Notebook
- DataGrip

## Data Source

The data was collected from Eurostat through its SDMX API.

- Dataset: `prc_ppp_ind_1`
- Indicator: GDP per capita in PPS
- Reference: EU-27 = 100
- Period: 2000–2025
- Countries: 27
- Observations: 702

## Data Pipeline

| File | Purpose |
|---|---|
| `collect_data.py` | Collects data from Eurostat |
| `clean_data.py` | Cleans and validates the data |
| `countries.csv` | Contains country names and regional classifications |
| `database.py` | Manages the database connection |
| `import_data.py` | Imports data into MariaDB |
| `queries.py` | Contains SQL queries |
| `economy_analysis.ipynb` | Statistical analysis and visualizations |

## Database Structure

The database consists of three tables:

- **geography:** Countries and regions.
- **indicator:** Economic indicators and measurement units.
- **observation:** Values for each country, indicator and year.

The database structure was designed to support additional annual economic indicators in the future.

## Visualizations

- Regional economic development between 2000 and 2025.
- Country ranking based on changes in PPS index points.
- Interactive comparison of all 27 EU countries over time.

The regional and country comparison charts were adapted from my previous project, [European Insights](https://github.com/Qanon1234/European-Insights-Economy-Employment-Society-).

## Key Findings

- The mean economic gap between Eastern and Western Europe decreased by 28.14%.
- The median gap decreased from 84 to 40 index points.
- All eleven Eastern European countries improved their PPS index.
- Italy experienced the largest decline, losing 26 index points.
- Sweden experienced the second-largest decline, losing 23 index points.

## Installation

Use Python 3.13 and install the dependencies listed in `requirements.txt`.

Create a `.env` file containing the database connection settings:

- `DB_HOST`
- `DB_PORT`
- `DB_USER`
- `DB_PASSWORD`
- `DB_NAME`

For a new database, use `schema.sql` to create the tables before running the import script. Do not rerun the import script against populated tables.

Open `notebooks/economy_analysis.ipynb` in VS Code, select the Python environment and run all cells.

## Run the dashboard

From the repository root, install the dependencies and start the Dash app using the same `.env` and populated MariaDB database as the notebook.

```powershell
python -m pip install -r requirements.txt
python dashboard/app.py
```

Open [EuroMetrics Dashboard](http://127.0.0.1:8050). The app reads indicator `1` at startup. The region filter applies to the charts and table, the country selector applies to the comparison and table, and the year range applies to the trend charts. The overview KPIs cover all countries, and the ranking and table always compare 2000 with 2025.

## Limitations

The analysis uses a single economic indicator, custom regional classifications and unweighted country averages. Some Eurostat observations are provisional. The analysis is descriptive and does not investigate underlying causes.
