from backend.app.database.connection import get_connection
from backend.app.core.config import DATABASE_PATH

print("Database path:", DATABASE_PATH)

conn = get_connection()

try:
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()

    print("\nDatabase connected successfully!")
    print("\nExisting tables:")

    for table in tables:
        print("-", table["name"])

finally:
    conn.close()