import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\export.csv"

print("Reading date columns...")

df = pd.read_csv(
    FILE,
    usecols=[
        "Ticket Created",
        "Date Created",
        "Date of Issue",
        "Time of Issue",
        "Form"
    ]
)

print("\nDATA TYPES:")
print(df.dtypes)

print("\nFORM VALUES:")
print(df["Form"].value_counts(dropna=False))

print("\nDATE CREATED RANGE:")
dates = pd.to_datetime(
    df["Date Created"],
    errors="coerce"
)
print("Minimum:", dates.min())
print("Maximum:", dates.max())

print("\nTICKET CREATED RANGE:")
ticket_dates = pd.to_datetime(
    df["Ticket Created"],
    errors="coerce"
)
print("Minimum:", ticket_dates.min())
print("Maximum:", ticket_dates.max())

print("\nDATE PARSING FAILURES:")
print("Date Created:", dates.isna().sum())
print("Ticket Created:", ticket_dates.isna().sum())

print("\nCOMPLETE.")