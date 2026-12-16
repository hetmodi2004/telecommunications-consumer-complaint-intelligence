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

## Running the Dashboard (Windows CMD)

The dashboard does not run directly from GitHub. You need Python, PostgreSQL, and a database named `fcc_complaints_db` containing the view `public.fcc_complaints_analytics_report2`.

**Step 1: Open Command Prompt**

Press `Windows + R`, type `cmd` and press Enter.

**Step 2: Go to the project folder**

Replace the path with the location of the project on your computer.

```bat
cd /d "C:\path\to\FCC_Capstone_Analytics"
```

**Step 3: Install the packages (first time only)**

```bat
python -m pip install -r requirements.txt
```

**Step 4: Add your database details (first time only)**

Inside the `dashboard` folder, create `.streamlit\secrets.toml`:

```toml
[postgres]
user = "postgres"
password = "YOUR_PASSWORD"
host = "localhost"
port = 5432
database = "fcc_complaints_db"
```

**Step 5: Start the dashboard**

```bat
cd dashboard
python -m streamlit run app.py
```

**Step 6: Open it in your browser**

If it does not open automatically, go to the Local URL shown in CMD, usually `http://localhost:8501`. Keep the CMD window open while using the dashboard.

**Step 7: Stop the dashboard**

Press `Ctrl + C` in the CMD window.

The data scripts use local file paths, which you need to change for your computer.

## Data

The dataset files are not included because of their size. Complaints are unverified allegations reported to the FCC.
