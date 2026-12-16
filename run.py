import pandas as pd

file_path = r"C:\University Of Europe\Capstone project\export.csv"

columns = [
    "Caller ID Number",
    "Advertiser Business Number"
]

counts = {
    col: {"total": 0, "empty": 0, "non_empty": 0}
    for col in columns
}

for chunk in pd.read_csv(
    file_path,
    dtype=str,
    keep_default_na=False,
    chunksize=100000
):
    for col in columns:
        values = chunk[col].str.strip()

        counts[col]["total"] += len(values)
        counts[col]["empty"] += (values == "").sum()
        counts[col]["non_empty"] += (values != "").sum()

print("\nSOURCE COLUMN ANALYSIS")

for col, result in counts.items():
    print(f"\n{col}")
    print(result)
