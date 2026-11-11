
import os
import oracledb
from dotenv import load_dotenv

# Load .env from the main project folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# Read database details
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_SERVICE = os.getenv("DB_SERVICE")


def get_connection():
    dsn = f"tcps://{DB_HOST}:{DB_PORT}/{DB_SERVICE}"

    connection = oracledb.connect(
        user=DB_USER,
        password=DB_PASSWORD,
        dsn=dsn
    )

    return connection


# Test database connection
if __name__ == "__main__":
    try:
        connection = get_connection()
        print("Successfully connected to Oracle Database!")

        cursor = connection.cursor()

        cursor.execute("SELECT * FROM DUAL")
        print("Test query result:", cursor.fetchone())

        cursor.close()
        connection.close()

    except Exception as e:
        print("Database connection failed:", e) 