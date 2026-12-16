import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Telecommunications Intelligence Centre",
    page_icon="📡",
    layout="wide",
)

TABLE = "public.fcc_complaints_analytics_report2"

PALETTE = [
    "#1F4E79", "#2E86AB", "#5FA8D3",
    "#E07A1F", "#7A8CA3", "#9BC1E0",
    "#B85C38", "#4C6A92",
]

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1400px;}
[data-testid="stMetric"] {background: #F7F9FC; border: 1px solid #E1E7EF; border-radius: 8px; padding: 14px 16px;}
[data-testid="stMetricLabel"] {color: #4B5563;}
[data-testid="stMetricValue"] {font-size: 1.7rem; color: #1F2937;}
</style>
""", unsafe_allow_html=True)


# ==================================================
# 2. DATABASE CONNECTION AND QUERY HELPERS
# ==================================================

@st.cache_resource
def get_database_engine():
    cfg = st.secrets["postgres"]
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=cfg["user"],
        password=cfg["password"],
        host=cfg["host"],
        port=int(cfg["port"]),
        database=cfg["database"],
    )
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(show_spinner=False, ttl=3600)
def query_df(_engine, sql, params=None):
    with _engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def pct(part, whole):
    return (part / whole * 100) if whole else 0.0


def style(fig, height=420):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#1F2937"),
        title_font_size=16,
        legend_title_text="",
    )
    return fig


def to_csv(df):
    return df.to_csv(index=False).encode("utf-8")


# ==================================================
# 3. HEADER
# ==================================================

st.title("Telecommunications Intelligence Centre")
st.caption(
    "FCC consumer complaint analysis: descriptive analytics, data quality "
    "assessment and rule-based decision support · University of Europe for "
    "Applied Sciences, M.Sc. Data Science capstone"
)


# ==================================================
# 4. MAIN APPLICATION
# ==================================================

try:
    engine = get_database_engine()

    # ---------- filter options ----------
    bounds_df = query_df(engine, f"""
        SELECT MIN(EXTRACT(YEAR FROM date_created))::int AS y0,
               MAX(EXTRACT(YEAR FROM date_created))::int AS y1
        FROM {TABLE} WHERE date_created IS NOT NULL
    """)
    year_bounds = (int(bounds_df.iloc[0]["y0"]), int(bounds_df.iloc[0]["y1"]))

    state_options = query_df(engine, f"""
        SELECT DISTINCT state FROM {TABLE}
        WHERE state IS NOT NULL AND TRIM(state) <> '' ORDER BY state
    """)["state"].tolist()

    form_options = query_df(engine, f"""
        SELECT DISTINCT form FROM {TABLE}
        WHERE form IS NOT NULL AND TRIM(form) <> '' ORDER BY form
    """)["form"].tolist()

    issue_options = query_df(engine, f"""
        SELECT DISTINCT issue FROM {TABLE}
        WHERE issue IS NOT NULL AND TRIM(issue) <> '' ORDER BY issue
    """)["issue"].tolist()

    # ---------- sidebar filters ----------
    st.sidebar.header("Filters")

    year_range = st.sidebar.slider(
        "Reporting years (date_created)",
        min_value=year_bounds[0],
        max_value=year_bounds[1],
        value=year_bounds,
    )
    sel_states = st.sidebar.multiselect(
        "State / territory", state_options, placeholder="All states"
    )
    sel_forms = st.sidebar.multiselect(
        "Submission form", form_options, placeholder="All forms"
    )
    sel_issues = st.sidebar.multiselect(
        "Complaint category", issue_options, placeholder="All categories"
    )
    st.sidebar.caption("Leave a filter empty to include all values.")

    with st.sidebar.expander("Rule thresholds (adjustable)"):
        st.caption(
            "Thresholds are design parameters of the rule-based insights, "
            "not research findings."
        )
        th = {
            "top_cat": st.number_input("Top category share (%)", 1, 100, 40),
            "top5": st.number_input("Top-five share (%)", 1, 100, 75),
            "billing": st.number_input("Billing share (%)", 1, 100, 15),
            "spike": st.number_input("Peak month vs monthly average (x)", 1.0, 10.0, 1.5, 0.1),
            "yoy": st.number_input("Year-on-year change (%)", 1, 100, 10),
            "state": st.number_input("Top state share (%)", 1, 100, 15),
            "phone": st.number_input("Phone channel share (%)", 1, 100, 70),
            "miss": st.number_input("Missing issue date (%)", 1, 100, 30),
            "unk": st.number_input("Unknown call/message type (%)", 1, 100, 50),
        }

    # ---------- WHERE clause (parameterised) ----------
    parts, params = [], {}
    if tuple(year_range) != year_bounds:
        parts.append("date_created >= :d0 AND date_created < :d1")
        params["d0"] = date(int(year_range[0]), 1, 1)
        params["d1"] = date(int(year_range[1]) + 1, 1, 1)
    if sel_states:
        parts.append("state = ANY(:states)")
        params["states"] = list(sel_states)
    if sel_forms:
        parts.append("form = ANY(:forms)")
        params["forms"] = list(sel_forms)
    if sel_issues:
        parts.append("issue = ANY(:issues)")
        params["issues"] = list(sel_issues)
    where = " AND ".join(parts) if parts else "TRUE"

    # ---------- core queries (cached) ----------
    k = query_df(engine, f"""
        SELECT COUNT(*) AS total_complaints,
               COUNT(*) FILTER (WHERE LOWER(TRIM(issue)) = 'unwanted calls') AS unwanted,
               COUNT(*) FILTER (WHERE LOWER(TRIM(issue)) = 'billing') AS billing,
               COUNT(*) FILTER (WHERE LOWER(TRIM(form)) = 'phone') AS phone,
               COUNT(DISTINCT state) AS n_states,
               COUNT(DISTINCT issue) AS n_categories
        FROM {TABLE} WHERE {where}
    """, params).iloc[0]

    total = int(k["total_complaints"])

    if total == 0:
        st.warning("No complaints match the selected filters.")
        st.stop()

    full_total = int(query_df(engine, f"SELECT COUNT(*) AS n FROM {TABLE}").iloc[0]["n"])

    category_df = query_df(engine, f"""
        SELECT issue, COUNT(*) AS complaint_count FROM {TABLE}
        WHERE {where} AND issue IS NOT NULL
        GROUP BY issue ORDER BY complaint_count DESC
    """, params)
    category_df["share_pct"] = category_df["complaint_count"] / total * 100
    category_df["cumulative_pct"] = category_df["share_pct"].cumsum()

    monthly_df = query_df(engine, f"""
        SELECT DATE_TRUNC('month', date_created)::date AS month,
               COUNT(*) AS complaint_count
        FROM {TABLE} WHERE {where} AND date_created IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """, params)
    monthly_df["month"] = pd.to_datetime(monthly_df["month"])

    year_issue_df = query_df(engine, f"""
        SELECT EXTRACT(YEAR FROM date_created)::int AS year, issue,
               COUNT(*) AS complaint_count
        FROM {TABLE}
        WHERE {where} AND date_created IS NOT NULL AND issue IS NOT NULL
        GROUP BY 1, 2
    """, params)

    state_df = query_df(engine, f"""
        SELECT UPPER(TRIM(state)) AS state, COUNT(*) AS complaint_count
        FROM {TABLE}
        WHERE {where} AND state IS NOT NULL AND TRIM(state) <> ''
        GROUP BY 1 ORDER BY complaint_count DESC
    """, params)
    state_df["share_pct"] = state_df["complaint_count"] / total * 100

    form_df = query_df(engine, f"""
        SELECT form, COUNT(*) AS complaint_count FROM {TABLE}
        WHERE {where} AND form IS NOT NULL
        GROUP BY form ORDER BY complaint_count DESC
    """, params)

    method_df = query_df(engine, f"""
        SELECT method, COUNT(*) AS complaint_count FROM {TABLE}
        WHERE {where} AND method IS NOT NULL
        GROUP BY method ORDER BY complaint_count DESC
    """, params)

    # ---------- data quality queries (guarded) ----------
    quality = None
    status_df = None
    quality_error = None
    try:
        quality = query_df(engine, f"""
            SELECT COUNT(*) AS n,
                   COUNT(*) - COUNT(DISTINCT ticket_id) AS dup_ticket_ids,
                   COUNT(*) FILTER (WHERE date_of_issue IS NULL) AS miss_date_issue,
                   COUNT(*) FILTER (WHERE time_of_issue IS NULL
                                    OR TRIM(time_of_issue::text) = '') AS miss_time_issue,
                   COUNT(*) FILTER (WHERE LOWER(TRIM(type_of_call_or_message)) = 'unknown') AS unk_call,
                   COUNT(*) FILTER (WHERE LOWER(TRIM(type_of_property_goods_or_services)) = 'unknown') AS unk_prop,
                   COUNT(*) FILTER (WHERE date_created::date = ticket_created::date) AS date_match
            FROM {TABLE} WHERE {where}
        """, params).iloc[0]

        status_df = query_df(engine, f"""
            SELECT 'Date' AS field, date_quality_status AS status, COUNT(*) AS records
              FROM {TABLE} WHERE {where} GROUP BY 2
            UNION ALL
            SELECT 'ZIP', zip_quality_status, COUNT(*)
              FROM {TABLE} WHERE {where} GROUP BY 2
            UNION ALL
            SELECT 'State', state_quality_status, COUNT(*)
              FROM {TABLE} WHERE {where} GROUP BY 2
            UNION ALL
            SELECT 'City', city_quality_status, COUNT(*)
              FROM {TABLE} WHERE {where} GROUP BY 2
            UNION ALL
            SELECT 'Issue', issue_quality_status, COUNT(*)
              FROM {TABLE} WHERE {where} GROUP BY 2
        """, params)
        status_df["status"] = status_df["status"].fillna("Not recorded")
        status_df["pct"] = status_df["records"] / status_df.groupby("field")["records"].transform("sum") * 100
    except Exception as qe:
        quality_error = qe

    # ---------- sidebar summary ----------
    st.sidebar.markdown("---")
    st.sidebar.metric("Complaints in selection", f"{total:,}")
    st.sidebar.caption(f"{pct(total, full_total):.1f}% of {full_total:,} records")

    # ==================================================
    # 5. TABS
    # ==================================================

    tab_overview, tab_trends, tab_categories, tab_geo, tab_quality, tab_insights, tab_records = st.tabs([
        "Overview", "Trends", "Categories", "Geography",
        "Data Quality", "Rule-Based Insights", "Records & Export",
    ])

    # ---------------- OVERVIEW ----------------
    with tab_overview:
        top5_share = pct(category_df.head(5)["complaint_count"].sum(), total)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total complaints", f"{total:,}")
        c2.metric("Unwanted Calls share", f"{pct(int(k['unwanted']), total):.2f}%")
        c3.metric("Billing share", f"{pct(int(k['billing']), total):.2f}%")
        c4.metric("Top five categories", f"{top5_share:.2f}%")

        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Phone submissions", f"{pct(int(k['phone']), total):.2f}%")
        c6.metric("States / territories", f"{int(k['n_states']):,}")
        c7.metric("Complaint categories", f"{int(k['n_categories']):,}")
        if not monthly_df.empty:
            c8.metric(
                "Date range",
                f"{monthly_df['month'].min():%Y-%m} to {monthly_df['month'].max():%Y-%m}",
            )

        left, right = st.columns(2)
        with left:
            fig = px.line(
                monthly_df, x="month", y="complaint_count",
                title="Monthly complaint volume",
                labels={"month": "Month", "complaint_count": "Complaints"},
                color_discrete_sequence=PALETTE,
            )
            st.plotly_chart(style(fig, 380), use_container_width=True, key="ov_trend")
        with right:
            top5 = category_df.head(5).sort_values("complaint_count")
            fig = px.bar(
                top5, x="complaint_count", y="issue", orientation="h",
                title="Five largest categories", text="complaint_count",
                labels={"complaint_count": "Complaints", "issue": ""},
                color_discrete_sequence=PALETTE,
            )
            fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
            st.plotly_chart(style(fig, 380), use_container_width=True, key="ov_top5")

        with st.expander("Dataset summary"):
            db_name = query_df(engine, "SELECT current_database() AS db").iloc[0]["db"]
            n_cols = len(query_df(engine, """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'fcc_complaints_analytics_report2'
            """))
            s1, s2, s3 = st.columns(3)
            s1.write(f"**Database:** {db_name}")
            s1.write("**Schema:** public")
            s2.write("**Analytical view:** fcc_complaints_analytics_report2")
            s2.write(f"**Columns:** {n_cols}")
            s3.write(f"**Records in full dataset:** {full_total:,}")
            s3.write(f"**Records in selection:** {total:,}")
            st.caption(
                "Complaints are allegations reported to the FCC and have not "
                "been verified. Dates and trends use date_created."
            )

    # ---------------- TRENDS ----------------
    with tab_trends:
        st.subheader("Complaint trends over time")

        show_avg = st.checkbox("Show 12-month moving average", value=True)
        trend = monthly_df.copy()
        trend["moving_avg"] = trend["complaint_count"].rolling(12, min_periods=12).mean()
        fig = px.line(
            trend, x="month", y="complaint_count",
            title="Monthly complaint volume",
            labels={"month": "Month", "complaint_count": "Complaints"},
            color_discrete_sequence=PALETTE,
        )
        if show_avg:
            fig.add_scatter(
                x=trend["month"], y=trend["moving_avg"],
                mode="lines", name="12-month average",
                line=dict(color="#E07A1F", width=2, dash="dash"),
            )
        st.plotly_chart(style(fig, 420), use_container_width=True, key="tr_monthly")

        yearly = monthly_df.assign(year=monthly_df["month"].dt.year).groupby("year").agg(
            complaint_count=("complaint_count", "sum"),
            months=("month", "nunique"),
        ).reset_index()
        yearly["coverage"] = yearly["months"].apply(
            lambda m: "Complete (12 months)" if m == 12 else "Partial year"
        )

        t1, t2 = st.columns(2)
        with t1:
            fig = px.bar(
                yearly, x="year", y="complaint_count", color="coverage",
                title="Complaints per year",
                labels={"year": "Year", "complaint_count": "Complaints"},
                color_discrete_sequence=[PALETTE[0], PALETTE[3]],
            )
            fig.update_xaxes(type="category")
            st.plotly_chart(style(fig, 400), use_container_width=True, key="tr_yearly")
        with t2:
            n_top = st.slider("Categories to compare", 3, 8, 5, key="tr_ntop")
            top_names = category_df.head(n_top)["issue"].tolist()
            cat_year = year_issue_df[year_issue_df["issue"].isin(top_names)]
            fig = px.line(
                cat_year, x="year", y="complaint_count", color="issue",
                markers=True, title="Top categories by year",
                labels={"year": "Year", "complaint_count": "Complaints"},
                color_discrete_sequence=PALETTE,
            )
            st.plotly_chart(style(fig, 400), use_container_width=True, key="tr_catyear")

        st.caption("Years with fewer than 12 months in the selection are marked as partial.")
        st.download_button(
            "Download monthly trend (CSV)", to_csv(monthly_df),
            file_name="monthly_complaints.csv", mime="text/csv",
        )

    # ---------------- CATEGORIES ----------------
    with tab_categories:
        st.subheader("Complaint categories")

        n_cat = st.slider("Number of categories to display", 5, 20, 10, key="cat_n")
        top_n = category_df.head(n_cat).sort_values("complaint_count")
        fig = px.bar(
            top_n, x="complaint_count", y="issue", orientation="h",
            title=f"Top {n_cat} complaint categories", text="complaint_count",
            labels={"complaint_count": "Complaints", "issue": ""},
            color_discrete_sequence=PALETTE,
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        st.plotly_chart(style(fig, 90 + 36 * n_cat), use_container_width=True, key="cat_bar")

        table = category_df.rename(columns={
            "issue": "Category", "complaint_count": "Complaints",
            "share_pct": "Share (%)", "cumulative_pct": "Cumulative (%)",
        })
        st.dataframe(
            table.style.format({"Complaints": "{:,.0f}", "Share (%)": "{:.2f}", "Cumulative (%)": "{:.2f}"}),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "Download category table (CSV)", to_csv(table),
            file_name="complaint_categories.csv", mime="text/csv",
        )

        f1, f2 = st.columns(2)
        with f1:
            fig = px.bar(
                form_df.head(10), x="form", y="complaint_count",
                title="Submission form", labels={"form": "", "complaint_count": "Complaints"},
                color_discrete_sequence=PALETTE,
            )
            st.plotly_chart(style(fig, 360), use_container_width=True, key="cat_form")
        with f2:
            fig = px.bar(
                method_df.head(10), x="method", y="complaint_count",
                title="Submission method", labels={"method": "", "complaint_count": "Complaints"},
                color_discrete_sequence=PALETTE,
            )
            st.plotly_chart(style(fig, 360), use_container_width=True, key="cat_method")

    # ---------------- GEOGRAPHY ----------------
    with tab_geo:
        st.subheader("Geographical distribution")

        n_state = st.slider("Number of states to display", 5, 25, 10, key="geo_n")
        top_states = state_df.head(n_state).sort_values("complaint_count")
        g1, g2 = st.columns([1, 1])
        with g1:
            fig = px.bar(
                top_states, x="complaint_count", y="state", orientation="h",
                title=f"Top {n_state} states by complaint volume",
                text="complaint_count",
                labels={"complaint_count": "Complaints", "state": ""},
                color_discrete_sequence=PALETTE,
            )
            fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
            st.plotly_chart(style(fig, 90 + 30 * n_state), use_container_width=True, key="geo_bar")
        with g2:
            fig = px.choropleth(
                state_df, locations="state", locationmode="USA-states",
                color="complaint_count", scope="usa",
                color_continuous_scale="Blues",
                title="Complaints by state",
                labels={"complaint_count": "Complaints"},
            )
            st.plotly_chart(style(fig, 90 + 30 * n_state), use_container_width=True, key="geo_map")
        st.caption("The map shows entries stored as two-letter US state codes; other values appear only in the table.")

        geo_table = state_df.rename(columns={
            "state": "State", "complaint_count": "Complaints", "share_pct": "Share (%)",
        })
        st.dataframe(
            geo_table.style.format({"Complaints": "{:,.0f}", "Share (%)": "{:.2f}"}),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "Download state table (CSV)", to_csv(geo_table),
            file_name="complaints_by_state.csv", mime="text/csv",
        )

    # ---------------- DATA QUALITY ----------------
    with tab_quality:
        st.subheader("Data quality overview")

        if quality_error is not None or quality is None:
            st.warning("The data quality queries could not be completed.")
            st.code(str(quality_error))
        else:
            n = int(quality["n"])
            q1, q2, q3, q4 = st.columns(4)
            q1.metric("Missing date_of_issue", f"{pct(int(quality['miss_date_issue']), n):.1f}%")
            q2.metric("Missing time_of_issue", f"{pct(int(quality['miss_time_issue']), n):.1f}%")
            q3.metric("Unknown call/message type", f"{pct(int(quality['unk_call']), n):.1f}%")
            q4.metric("Unknown property field", f"{pct(int(quality['unk_prop']), n):.1f}%")

            q5, q6, q7 = st.columns(3)
            match_pct = pct(int(quality["date_match"]), n)
            q5.metric("date_created = ticket_created", f"{match_pct:.2f}%")
            q6.metric("One-day or other difference", f"{100 - match_pct:.2f}%")
            q7.metric("Duplicate ticket_id values", f"{int(quality['dup_ticket_ids']):,}")

            fig = px.bar(
                status_df, x="pct", y="field", color="status", orientation="h",
                title="Quality status by field (share of records)",
                labels={"pct": "Share of records (%)", "field": "", "status": "Status"},
                color_discrete_sequence=PALETTE,
            )
            fig.update_layout(barmode="stack")
            st.plotly_chart(style(fig, 360), use_container_width=True, key="dq_status")

            with st.expander("Quality status counts"):
                st.dataframe(
                    status_df.rename(columns={
                        "field": "Field", "status": "Status",
                        "records": "Records", "pct": "Share (%)",
                    }).style.format({"Records": "{:,.0f}", "Share (%)": "{:.2f}"}),
                    use_container_width=True, hide_index=True,
                )
            st.caption(
                "Figures are calculated for the current filter selection. The cause of date "
                "differences is not established, and exact-duplicate groups are analysed "
                "separately in SQL. No records are removed or altered."
            )

    # ---------------- RULE-BASED INSIGHTS ----------------
    with tab_insights:
        st.subheader("Rule-based business insights")
        st.caption(
            "Each insight comes from a visible rule applied to the current filter selection. "
            "Thresholds can be changed in the sidebar. The insights describe patterns in "
            "reported complaints and do not explain their causes."
        )

        rows = []

        def add_rule(rule, observed, threshold, flag, flag_msg, ok_msg):
            rows.append({
                "Rule": rule, "Observed": observed, "Threshold": threshold,
                "Result": "Flag" if flag else "Within threshold",
                "Interpretation": flag_msg if flag else ok_msg,
            })

        # 1. Top category concentration
        top_cat = category_df.iloc[0]
        add_rule(
            "Category concentration",
            f"{top_cat['share_pct']:.2f}%", f">= {th['top_cat']}%",
            top_cat["share_pct"] >= th["top_cat"],
            f"'{top_cat['issue']}' accounts for a large share of the selected complaints.",
            f"No single category dominates; the largest is '{top_cat['issue']}'.",
        )

        # 2. Top five concentration
        add_rule(
            "Top-five concentration",
            f"{top5_share:.2f}%", f">= {th['top5']}%",
            top5_share >= th["top5"],
            "Complaints are concentrated in a small number of categories.",
            "Complaints are spread across many categories.",
        )

        # 3. Billing share
        billing_share = pct(int(k["billing"]), total)
        add_rule(
            "Billing share",
            f"{billing_share:.2f}%", f">= {th['billing']}%",
            billing_share >= th["billing"],
            "Billing is a substantial part of the selected complaints.",
            "Billing complaints are below the threshold.",
        )

        # 4. Peak month
        if len(monthly_df) >= 3:
            avg_month = monthly_df["complaint_count"].mean()
            peak = monthly_df.loc[monthly_df["complaint_count"].idxmax()]
            ratio = peak["complaint_count"] / avg_month if avg_month else 0
            add_rule(
                "Peak month vs average",
                f"{ratio:.2f}x ({peak['month']:%Y-%m})", f">= {th['spike']}x",
                ratio >= th["spike"],
                f"{peak['month']:%B %Y} is well above the average monthly volume.",
                "No month stands far above the average monthly volume.",
            )

        # 5. Year-on-year change (complete years only)
        yr = monthly_df.assign(year=monthly_df["month"].dt.year).groupby("year").agg(
            complaints=("complaint_count", "sum"), months=("month", "nunique")
        ).reset_index()
        full_years = yr[yr["months"] == 12].sort_values("year")
        if len(full_years) >= 2:
            prev, last = full_years.iloc[-2], full_years.iloc[-1]
            change = (last["complaints"] - prev["complaints"]) / prev["complaints"] * 100
            direction = "increased" if change > 0 else "decreased"
            add_rule(
                "Year-on-year change (complete years)",
                f"{change:+.1f}% ({int(prev['year'])} to {int(last['year'])})",
                f"+/- {th['yoy']}%",
                abs(change) >= th["yoy"],
                f"Complaint volume {direction} between {int(prev['year'])} and {int(last['year'])}.",
                "Year-on-year change is within the threshold.",
            )

        # 6. Top state share
        if not state_df.empty:
            ts = state_df.iloc[0]
            add_rule(
                "Geographical concentration",
                f"{ts['share_pct']:.2f}% ({ts['state']})", f">= {th['state']}%",
                ts["share_pct"] >= th["state"],
                f"{ts['state']} accounts for a large share of the selected complaints.",
                "No single state dominates the selected complaints.",
            )

        # 7. Phone channel
        phone_share = pct(int(k["phone"]), total)
        add_rule(
            "Phone submission channel",
            f"{phone_share:.2f}%", f">= {th['phone']}%",
            phone_share >= th["phone"],
            "Most complaints were submitted by phone.",
            "Phone is not the overwhelming submission channel.",
        )

        # 8-9. Data quality cautions
        if quality is not None:
            n = int(quality["n"])
            miss = pct(int(quality["miss_date_issue"]), n)
            add_rule(
                "Missing issue date",
                f"{miss:.1f}%", f">= {th['miss']}%", miss >= th["miss"],
                "Many records lack date_of_issue, so analysis of when issues occurred is limited.",
                "Missing issue dates are below the threshold.",
            )
            unk = pct(int(quality["unk_call"]), n)
            add_rule(
                "Unknown call/message type",
                f"{unk:.1f}%", f">= {th['unk']}%", unk >= th["unk"],
                "Many records have an Unknown call or message type; subtype results should be read with caution.",
                "Unknown call/message types are below the threshold.",
            )

        rules_df = pd.DataFrame(rows)
        flagged = rules_df[rules_df["Result"] == "Flag"]

        m1, m2 = st.columns(2)
        m1.metric("Rules evaluated", len(rules_df))
        m2.metric("Rules flagged", len(flagged))

        if flagged.empty:
            st.success("No rule is flagged for the current selection.")
        else:
            for _, r in flagged.iterrows():
                st.warning(f"**{r['Rule']}** ({r['Observed']}): {r['Interpretation']}")

        st.markdown("**Rule evaluation table**")
        st.dataframe(rules_df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download rule evaluation (CSV)", to_csv(rules_df),
            file_name="rule_based_insights.csv", mime="text/csv",
        )

    # ---------------- RECORDS & EXPORT ----------------
    with tab_records:
        st.subheader("Complaint records and export")

        all_columns = [
            "ticket_id", "ticket_created", "date_created", "date_of_issue",
            "form", "method", "issue", "type_of_call_or_message",
            "city", "state", "zip",
        ]
        r1, r2 = st.columns([2, 1])
        chosen_cols = r1.multiselect("Columns", all_columns, default=all_columns)
        row_limit = r2.selectbox("Maximum rows", [1000, 10000, 50000, 100000], index=0)

        st.caption(
            f"{total:,} records match the filters. Records are sorted by newest "
            "date_created and limited to the selected maximum."
        )

        if st.checkbox("Load filtered records"):
            if not chosen_cols:
                st.warning("Select at least one column.")
            else:
                records = query_df(engine, f"""
                    SELECT {", ".join(chosen_cols)}
                    FROM {TABLE} WHERE {where}
                    ORDER BY date_created DESC NULLS LAST
                    LIMIT :row_limit
                """, {**params, "row_limit": int(row_limit)})

                st.write(f"Loaded **{len(records):,}** records (preview shows the first 500).")
                st.dataframe(records.head(500), use_container_width=True, hide_index=True)
                st.download_button(
                    f"Download {len(records):,} records (CSV)", to_csv(records),
                    file_name="filtered_complaints.csv", mime="text/csv",
                )

    st.markdown("---")
    st.caption(
        "Telecommunications Intelligence Centre · Master's capstone project · "
        "Descriptive analytics, business intelligence and rule-based decision support. "
        "Complaints are unverified allegations reported to the FCC."
    )

except Exception as error:
    st.error("Database connection or dashboard analytics failed.")
    st.write("Error type:", type(error).__name__)
    st.code(str(error))
    st.info(
        "Check that the error does not contain private connection details "
        "before sharing it. The database password is never printed."
    )