import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

print("Checking ZIP codes...")
print()

zip_values = pd.read_csv(
    FILE,
    usecols=["Zip"],
    dtype={"Zip": "string"}
)

zip_values["Zip"] = zip_values["Zip"].str.strip()

# Ignore Unknown values
valid_zip = zip_values[
    zip_values["Zip"].notna() &
    (zip_values["Zip"] != "Unknown")
].copy()

# Count digits
valid_zip["Zip_Length"] = valid_zip["Zip"].str.len()

print("ZIP LENGTH COUNTS:")
print(valid_zip["Zip_Length"].value_counts().sort_index())

print("\nZIP CODES WITH FEWER THAN 5 DIGITS:")
short_zip = valid_zip[valid_zip["Zip_Length"] < 5]
print("Count:", len(short_zip))

print("\nSAMPLE:")
print(short_zip["Zip"].value_counts().head(20))

print("\nCOMPLETE.")