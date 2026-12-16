import pandas as pd
import os

INPUT_FILE = r"C:\University Of Europe\Capstone project\export.csv"
OUTPUT_FILE = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

KEEP_COLUMNS = [
    "Ticket ID",
    "Ticket Created",
    "Date Created",
    "Date of Issue",
    "Time of Issue",
    "Form",
    "Method",
    "Issue",
    "City",
    "State",
    "Zip",
    "Location (Center point of the Zip Code)",
    "Type of Call or Messge",
    "Type of Property Goods or Services"
]

if os.path.exists(OUTPUT_FILE):
    os.remove(OUTPUT_FILE)

print("Starting data cleaning...")
print("Raw file:", INPUT_FILE)
print("Output file:", OUTPUT_FILE)
print()

first_chunk = True
total_rows = 0

for chunk in pd.read_csv(
    INPUT_FILE,
    usecols=KEEP_COLUMNS,
    chunksize=100_000
):

    # Convert date columns
    chunk["Ticket Created"] = pd.to_datetime(
        chunk["Ticket Created"],
        errors="coerce"
    )

    chunk["Date Created"] = pd.to_datetime(
        chunk["Date Created"],
        errors="coerce"
    )

    chunk["Date of Issue"] = pd.to_datetime(
        chunk["Date of Issue"],
        errors="coerce"
    )

    # Clean text columns
    text_columns = [
        "Form",
        "Method",
        "Issue",
        "City",
        "State",
        "Type of Call or Messge",
        "Type of Property Goods or Services"
    ]

    for column in text_columns:
        chunk[column] = chunk[column].astype("string").str.strip()
        chunk[column] = chunk[column].fillna("Unknown")

    # Clean ZIP codes
    chunk["Zip"] = chunk["Zip"].astype("string")
    chunk["Zip"] = chunk["Zip"].str.replace(
        r"\.0$", "", regex=True
    )
    chunk["Zip"] = chunk["Zip"].str.strip()

    # Treat zero as unknown
    chunk.loc[chunk["Zip"] == "0", "Zip"] = pd.NA

    # Restore leading zeros
    chunk["Zip"] = chunk["Zip"].str.zfill(5)

    # Replace missing ZIP values
    chunk["Zip"] = chunk["Zip"].fillna("Unknown")

    # Clean location
    chunk["Location (Center point of the Zip Code)"] = (
        chunk["Location (Center point of the Zip Code)"]
        .astype("string")
        .str.strip()
        .fillna("Unknown")
    )

    # Save cleaned chunk
    chunk.to_csv(
        OUTPUT_FILE,
        mode="w" if first_chunk else "a",
        header=first_chunk,
        index=False
    )

    first_chunk = False
    total_rows += len(chunk)

    print(f"Processed {total_rows:,} rows...", end="\r")

print("\n")
print("=" * 60)
print("CLEANING COMPLETE")
print("=" * 60)
print(f"Rows processed: {total_rows:,}")
print(f"Output file: {OUTPUT_FILE}")
print()