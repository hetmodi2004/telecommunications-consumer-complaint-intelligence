import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

print("Starting final data validation...")
print()

total_rows = 0
duplicate_ticket_ids = 0
missing_values = None
invalid_zips = 0
invalid_ticket_dates = 0
invalid_created_dates = 0

for chunk in pd.read_csv(
    FILE,
    chunksize=100_000,
    dtype={"Zip": "string"}
):
    total_rows += len(chunk)

    # Duplicate Ticket IDs within each chunk
    duplicate_ticket_ids += chunk["Ticket ID"].duplicated().sum()

    # Missing values
    current_missing = chunk.isna().sum()

    if missing_values is None:
        missing_values = current_missing
    else:
        missing_values = missing_values.add(
            current_missing,
            fill_value=0
        )

    # Date validation
    ticket_dates = pd.to_datetime(
        chunk["Ticket Created"],
        errors="coerce"
    )

    created_dates = pd.to_datetime(
        chunk["Date Created"],
        errors="coerce"
    )

    invalid_ticket_dates += ticket_dates.isna().sum()
    invalid_created_dates += created_dates.isna().sum()

    # ZIP validation
    known_zips = chunk[
        chunk["Zip"].notna() &
        (chunk["Zip"] != "Unknown")
    ]["Zip"]

    invalid_zips += (
        ~known_zips.str.fullmatch(r"\d{5}")
    ).sum()

    print(f"Validated {total_rows:,} rows...", end="\r")

print("\n")
print("=" * 60)
print("FINAL DATA VALIDATION")
print("=" * 60)

print(f"\nTotal rows: {total_rows:,}")

print(f"\nDuplicate Ticket IDs within chunks: {duplicate_ticket_ids:,}")

print("\nMissing values:")
print(missing_values.sort_values(ascending=False).to_string())

print(f"\nInvalid Ticket Created dates: {invalid_ticket_dates:,}")
print(f"Invalid Date Created dates: {invalid_created_dates:,}")

print(f"\nInvalid ZIP codes: {invalid_zips:,}")

print("\n" + "=" * 60)
print("VALIDATION COMPLETE")
print("=" * 60)