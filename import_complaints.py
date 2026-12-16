import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime
from getpass import getpass

# ==========================================
# FILE AND DATABASE SETTINGS
# ==========================================

CSV_PATH = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

DB_NAME = "fcc_complaints_db"
DB_USER = "postgres"
DB_HOST = "localhost"
DB_PORT = 5432

BATCH_SIZE = 2000

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def clean_text(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.lower() in ("", "nan", "nat", "none"):
        return None

    return value


def parse_datetime(value):
    value = clean_text(value)

    if value is None:
        return None

    try:
        return pd.to_datetime(value, errors="coerce").to_pydatetime()
    except (ValueError, TypeError, AttributeError):
        return None


def parse_date(value):
    value = parse_datetime(value)

    if value is None or pd.isna(value):
        return None

    return value.date()


def parse_time(value):
    value = clean_text(value)

    if value is None:
        return None

    # Examples: 1:17 p.m., 6:53 pm, 14:30
    value = value.lower().replace(".", "").strip()

    for fmt in ("%I:%M %p", "%I:%M:%S %p",
                "%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(value, fmt).time()
        except ValueError:
            continue

    return None


def parse_ticket_id(value):
    value = clean_text(value)

    if value is None:
        raise ValueError("A complaint record has a missing Ticket ID.")

    return int(value)


def parse_zip(value):
    value = clean_text(value)

    if value is None:
        return None

    # Preserve ZIP codes as text and restore leading zeros
    # where a four-digit numeric ZIP was read.
    if value.isdigit() and len(value) < 5:
        value = value.zfill(5)

    return value[:5]


# ==========================================
# CONNECT TO POSTGRESQL
# ==========================================

password = getpass("Enter your PostgreSQL password: ")

connection = psycopg2.connect(
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    user=DB_USER,
    password=password
)

cursor = connection.cursor()

# Confirm the expected table exists.
cursor.execute("""
    SELECT COUNT(*)
    FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name = 'fcc_complaints';
""")

if cursor.fetchone()[0] != 1:
    raise RuntimeError(
        "Table fcc_complaints was not found. "
        "Check the database and table name."
    )

# ==========================================
# IMPORT CSV IN SMALL BATCHES
# ==========================================

insert_sql = """
    INSERT INTO fcc_complaints (
        ticket_id,
        ticket_created,
        date_created,
        date_of_issue,
        time_of_issue,
        form,
        method,
        issue,
        type_of_call_or_message,
        city,
        state,
        zip,
        location,
        type_of_property_goods_or_services
    )
    VALUES %s
    ON CONFLICT (ticket_id) DO NOTHING;
"""

total_processed = 0

try:
    for chunk in pd.read_csv(
        CSV_PATH,
        chunksize=BATCH_SIZE,
        dtype={
            "Ticket ID": "string",
            "Zip": "string"
        }
    ):
        records = []

        for row in chunk.itertuples(index=False, name=None):
            (
                ticket_id,
                ticket_created,
                date_created,
                date_of_issue,
                time_of_issue,
                form,
                method,
                issue,
                call_type,
                city,
                state,
                zip_code,
                location,
                property_type
            ) = row

            record = (
                parse_ticket_id(ticket_id),
                parse_datetime(ticket_created),
                parse_date(date_created),
                parse_date(date_of_issue),
                parse_time(time_of_issue),
                clean_text(form),
                clean_text(method),
                clean_text(issue),
                clean_text(call_type),
                clean_text(city),
                clean_text(state),
                parse_zip(zip_code),
                clean_text(location),
                clean_text(property_type)
            )

            records.append(record)

        execute_values(
            cursor,
            insert_sql,
            records,
            page_size=500
        )

        # Commit each chunk so the entire dataset is not
        # held in one long database transaction.
        connection.commit()

        total_processed += len(records)

        print(
            f"Processed {total_processed:,} CSV records..."
        )

    cursor.execute("SELECT COUNT(*) FROM fcc_complaints;")
    total_in_database = cursor.fetchone()[0]

    print("\nIMPORT FINISHED!")
    print(f"CSV records processed: {total_processed:,}")
    print(f"Records currently in database: {total_in_database:,}")

except Exception:
    connection.rollback()
    print("\nAn error occurred during import.")
    print("Check the error message above before trying again.")
    raise

finally:
    cursor.close()
    connection.close()