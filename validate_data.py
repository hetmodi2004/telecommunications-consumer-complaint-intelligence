import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

print("Starting validation...")
print()

df = pd.read_csv(FILE, nrows=1000)

print("=" * 60)
print("COLUMNS")
print("=" * 60)
print(df.columns.tolist())

print("\n" + "=" * 60)
print("DATA TYPES")
print("=" * 60)
print(df.dtypes)

print("\n" + "=" * 60)
print("MISSING VALUES - FIRST 1,000 ROWS")
print("=" * 60)
print(df.isna().sum())

print("\n" + "=" * 60)
print("FIRST 5 ROWS")
print("=" * 60)
print(df.head().to_string())

print("\n" + "=" * 60)
print("VALIDATION COMPLETE")
print("=" * 60)