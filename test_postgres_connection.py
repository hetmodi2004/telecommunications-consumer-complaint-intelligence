
from sqlalchemy import create_engine, text
from getpass import getpass

# PostgreSQL connection details
host = "localhost"
port = "5432"
database = "fcc_complaints_db"
username = input("Enter PostgreSQL username: ")
password = getpass("Enter PostgreSQL password: ")

# Create database connection
connection_url = (
    f"postgresql+psycopg2://{username}:{password}"
    f"@{host}:{port}/{database}"
)

engine = create_engine(connection_url)

# Test connection
try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user, version()")
        )
        row = result.fetchone()

        print("\nPostgreSQL connection successful!")
        print("Database:", row[0])
        print("User:", row[1])
        print("PostgreSQL version:", row[2])

except Exception as error:
    print("\nDatabase connection failed.")
    print(error)

finally:
    engine.dispose()
