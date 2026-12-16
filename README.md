# Telecommunications Consumer Complaint Intelligence and Business Intelligence Decision Support System

Individual Master's capstone project, M.Sc. Data Science, University of Europe for Applied Sciences (UE), Germany.

**Author:** Het Modi

## Overview

This project analyses the official FCC Consumer Complaints Dataset (3,694,990 records, about 656 MB) and presents the results in an interactive Streamlit dashboard with rule-based decision support.

## Methodology

1. Data ingestion
2. Data quality assessment
3. Data cleaning
4. SQL analytics
5. KPI development
6. Dashboard development
7. Rule-based decision support

## Technologies

| Area | Tools |
|---|---|
| Programming | Python, Pandas, SQL |
| Database | PostgreSQL 18.6, SQLAlchemy |
| Dashboard | Streamlit, Plotly |
| Concepts | Power BI |

## Dashboard Features

- Filters for year, state, submission form and complaint category
- Overview, trends, categories and geography
- Data quality overview
- Rule-based insights with adjustable thresholds
- Record export to CSV

## Running Locally

The dashboard needs a PostgreSQL database named `fcc_complaints_db` containing the view `public.fcc_complaints_analytics_report2`.

1. Install the packages:

```bash
pip install -r requirements.txt
```

2. Create `.streamlit/secrets.toml` with your own details:

```toml
[postgres]
user = "postgres"
password = "YOUR_PASSWORD"
host = "localhost"
port = 5432
database = "fcc_complaints_db"
```

3. Start the dashboard:

```bash
streamlit run app.py
```

The data scripts use local file paths, which you need to change for your computer.

## Data

The dataset files are not included because of their size. Complaints are unverified allegations reported to the FCC.
