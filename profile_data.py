import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\export.csv"

total_rows = 0
total_duplicates = 0
missing_values = None
unique_issues = set()
unique_methods = set()
unique_states = set()

print("Starting full dataset profiling...")
print("This may take a few minutes for the 709 MB file.\n")

for chunk in pd.read_csv(FILE, chunksize=100_000):

    total_rows += len(chunk)

    total_duplicates += chunk.duplicated().sum()

    current_missing = chunk.isna().sum()

    if missing_values is None:
        missing_values = current_missing
    else:
        missing_values = missing_values.add(
            current_missing,
            fill_value=0
        )

    unique_issues.update(
        chunk["Issue"].dropna().unique()
    )

    unique_methods.update(
        chunk["Method"].dropna().unique()
    )

    unique_states.update(
        chunk["State"].dropna().unique()
    )

    print(
        f"Processed {total_rows:,} rows...",
        end="\r"
    )

print("\n")
print("=" * 60)
print("DATASET PROFILE")
print("=" * 60)

print(f"\nTotal rows: {total_rows:,}")

print(f"\nDuplicate rows: {total_duplicates:,}")

print("\nMissing values:")
print(
    missing_values
    .sort_values(ascending=False)
    .to_string()
)

print(f"\nUnique Issues: {len(unique_issues)}")
print(sorted(unique_issues))

print(f"\nUnique Methods: {len(unique_methods)}")
print(sorted(unique_methods))

print(f"\nUnique States: {len(unique_states)}")
print(sorted(unique_states))

print("\nProfiling complete.")