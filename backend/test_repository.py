from backend.app.database.connection import get_connection
from backend.app.database import repository


conn = get_connection()

try:
    foods = repository.get_all_foods(conn)

    print("Database repository working!")
    print("Total foods:", len(foods))

    print("\nFirst five foods:")

    for food in foods[:5]:
        print(
            food["id"],
            food["name"],
            food["calories_per_100g"]
        )

finally:
    conn.close()