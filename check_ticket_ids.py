import pandas as pd

FILE = r"C:\University Of Europe\Capstone project\cleaned_data.csv"

print("Checking Ticket ID uniqueness...")
print()

ticket_ids = pd.read_csv(
    FILE,
    usecols=["Ticket ID"]
)["Ticket ID"]

total = len(ticket_ids)
unique = ticket_ids.nunique()
duplicates = total - unique

print("=" * 60)
print("TICKET ID CHECK")
print("=" * 60)

print(f"\nTotal Ticket IDs: {total:,}")
print(f"Unique Ticket IDs: {unique:,}")
print(f"Duplicate Ticket IDs: {duplicates:,}")

if duplicates == 0:
    print("\nRESULT: Ticket ID is globally unique.")
else:
    print("\nRESULT: Duplicate Ticket IDs found.")

print("\nCOMPLETE.")