import sqlite3


MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack")


def one(row):
    return dict(row) if row else None


def all_rows(rows):
    return [dict(row) for row in rows]


# ======================== USERS ========================

def create_user(conn, name, email, password_hash, daily_calorie_goal=2000):
    cursor = conn.execute(
        """
        INSERT INTO users
        (name, email, password_hash, daily_calorie_goal)
        VALUES (?, ?, ?, ?)
        """,
        (name, email, password_hash, daily_calorie_goal),
    )
    conn.commit()
    return cursor.lastrowid


def get_user(conn, user_id):
    row = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    return one(row)


def get_user_by_email(conn, email):
    row = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    return one(row)


def update_calorie_goal(conn, user_id, goal):
    conn.execute(
        "UPDATE users SET daily_calorie_goal = ? WHERE id = ?",
        (goal, user_id),
    )
    conn.commit()


# ======================== FOODS ========================

def get_all_foods(conn):
    rows = conn.execute(
        "SELECT * FROM foods ORDER BY name"
    ).fetchall()

    return all_rows(rows)


def get_food(conn, food_id):
    row = conn.execute(
        "SELECT * FROM foods WHERE id = ?",
        (food_id,)
    ).fetchone()

    return one(row)


def search_foods(conn, text, limit=20):
    rows = conn.execute(
        """
        SELECT * FROM foods
        WHERE instr(lower(name), lower(?)) > 0
        ORDER BY name
        LIMIT ?
        """,
        (text, limit),
    ).fetchall()

    return all_rows(rows)


def add_custom_food(conn, food, user_id):
    cursor = conn.execute(
        """
        INSERT INTO foods (
            name, category, serving_unit, serving_grams,
            calories_per_100g, protein_per_100g,
            carbs_per_100g, fat_per_100g, fiber_per_100g,
            ai_prompt, is_custom, created_by, source
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 'User')
        """,
        (
            food["name"],
            food["category"],
            food["serving_unit"],
            food["serving_grams"],
            food["calories"],
            food["protein"],
            food["carbs"],
            food["fat"],
            food["fiber"],
            f"a photo of {food['name'].lower()}, a dish of food",
            user_id,
        ),
    )

    conn.commit()
    return cursor.lastrowid


# ======================== DAILY TOTALS ========================

def get_daily_totals(conn, user_id, day):
    day = day.isoformat() if hasattr(day, "isoformat") else str(day)

    row = conn.execute(
        """
        SELECT
            COUNT(*) AS meals_count,
            COALESCE(SUM(calories), 0) AS calories,
            COALESCE(SUM(protein), 0) AS protein,
            COALESCE(SUM(carbs), 0) AS carbs,
            COALESCE(SUM(fat), 0) AS fat,
            COALESCE(SUM(fiber), 0) AS fiber
        FROM food_logs
        WHERE user_id = ? AND log_date = ?
        """,
        (user_id, day),
    ).fetchone()

    return dict(row)


def get_calories_by_meal_type(conn, user_id, day):
    day = day.isoformat() if hasattr(day, "isoformat") else str(day)

    totals = {meal: 0 for meal in MEAL_TYPES}

    rows = conn.execute(
        """
        SELECT meal_type, SUM(calories) AS calories
        FROM food_logs
        WHERE user_id = ? AND log_date = ?
        GROUP BY meal_type
        """,
        (user_id, day),
    )

    for row in rows:
        totals[row["meal_type"]] = row["calories"]

    return totals
import json
from datetime import date, datetime, timedelta


# ======================== PREDICTIONS ========================

def add_prediction(
    conn, user_id, image_path, is_food,
    predicted_food_id, confidence, confidence_level, top3
):
    cursor = conn.execute(
        """
        INSERT INTO predictions (
            user_id, image_path, is_food, predicted_food_id,
            confidence, confidence_level, top3_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id, image_path, int(is_food),
            predicted_food_id, confidence,
            confidence_level, json.dumps(top3)
        )
    )

    conn.commit()
    return cursor.lastrowid


def get_prediction(conn, prediction_id, user_id):
    row = conn.execute(
        """
        SELECT * FROM predictions
        WHERE id = ? AND user_id = ?
        """,
        (prediction_id, user_id)
    ).fetchone()

    return one(row)


def user_owns_image(conn, user_id, image_path):
    row = conn.execute(
        """
        SELECT 1 FROM predictions
        WHERE user_id = ? AND image_path = ?
        LIMIT 1
        """,
        (user_id, image_path)
    ).fetchone()

    return row is not None


def get_unused_predictions(conn, max_age_hours):
    rows = conn.execute(
        """
        SELECT p.id, p.image_path
        FROM predictions AS p
        WHERE p.created_at < datetime('now', 'localtime', ?)
        AND NOT EXISTS (
            SELECT 1 FROM food_logs AS l
            WHERE l.prediction_id = p.id
        )
        """,
        (f"-{int(max_age_hours)} hours",)
    ).fetchall()

    return all_rows(rows)


def delete_predictions(conn, prediction_ids):
    conn.executemany(
        "DELETE FROM predictions WHERE id = ?",
        [(i,) for i in prediction_ids]
    )
    conn.commit()


# ======================== FOOD LOGS ========================

def _insert_log(
    conn, user_id, food_id, meal_type, grams,
    nutrients, quantity, prediction_id,
    was_corrected, eaten_at
):
    cursor = conn.execute(
        """
        INSERT INTO food_logs (
            user_id, food_id, prediction_id, meal_type,
            quantity, grams, calories, protein, carbs,
            fat, fiber, was_corrected, log_date, logged_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id, food_id, prediction_id, meal_type,
            quantity, grams,
            nutrients["calories"], nutrients["protein"],
            nutrients["carbs"], nutrients["fat"],
            nutrients["fiber"], int(was_corrected),
            eaten_at.date().isoformat(),
            eaten_at.strftime("%Y-%m-%d %H:%M:%S")
        )
    )

    return cursor.lastrowid


def add_food_log(
    conn, user_id, food_id, meal_type, grams,
    nutrients, quantity=None, prediction_id=None,
    was_corrected=False, eaten_at=None
):
    eaten_at = eaten_at or datetime.now()

    log_id = _insert_log(
        conn, user_id, food_id, meal_type, grams,
        nutrients, quantity, prediction_id,
        was_corrected, eaten_at
    )

    conn.commit()
    return log_id


def add_food_logs(
    conn, user_id, meal_type, entries,
    prediction_id=None, eaten_at=None
):
    eaten_at = eaten_at or datetime.now()

    try:
        ids = [
            _insert_log(
                conn, user_id, entry["food_id"],
                meal_type, entry["grams"],
                entry["nutrients"], entry["quantity"],
                prediction_id, entry["was_corrected"],
                eaten_at
            )
            for entry in entries
        ]

        conn.commit()
        return ids

    except Exception:
        conn.rollback()
        raise


def get_log(conn, log_id, user_id):
    row = conn.execute(
        """
        SELECT * FROM food_logs
        WHERE id = ? AND user_id = ?
        """,
        (log_id, user_id)
    ).fetchone()

    return one(row)


def update_food_log(
    conn, log_id, user_id, meal_type,
    grams, nutrients, quantity=None
):
    cursor = conn.execute(
        """
        UPDATE food_logs
        SET meal_type = ?, quantity = ?, grams = ?,
            calories = ?, protein = ?, carbs = ?,
            fat = ?, fiber = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            meal_type, quantity, grams,
            nutrients["calories"], nutrients["protein"],
            nutrients["carbs"], nutrients["fat"],
            nutrients["fiber"], log_id, user_id
        )
    )

    conn.commit()
    return cursor.rowcount == 1


def get_recent_foods(conn, user_id, limit=8):
    rows = conn.execute(
        """
        SELECT f.*
        FROM foods AS f
        JOIN (
            SELECT food_id, MAX(id) AS last_eaten
            FROM food_logs
            WHERE user_id = ?
            GROUP BY food_id
        ) AS r ON r.food_id = f.id
        ORDER BY r.last_eaten DESC, f.name
        LIMIT ?
        """,
        (user_id, limit)
    ).fetchall()

    return all_rows(rows)


def delete_food_log(conn, log_id, user_id):
    cursor = conn.execute(
        """
        DELETE FROM food_logs
        WHERE id = ? AND user_id = ?
        """,
        (log_id, user_id)
    )

    conn.commit()
    return cursor.rowcount == 1


def get_logs(conn, user_id, start_day, end_day):
    start_day = start_day.isoformat() if isinstance(start_day, date) else str(start_day)
    end_day = end_day.isoformat() if isinstance(end_day, date) else str(end_day)

    rows = conn.execute(
        """
        SELECT l.*, f.name AS food_name,
               f.serving_unit, f.serving_grams,
               p.image_path, p.confidence AS ai_confidence,
               guess.name AS ai_guess
        FROM food_logs AS l
        JOIN foods AS f ON f.id = l.food_id
        LEFT JOIN predictions AS p ON p.id = l.prediction_id
        LEFT JOIN foods AS guess ON guess.id = p.predicted_food_id
        WHERE l.user_id = ? AND l.log_date BETWEEN ? AND ?
        ORDER BY l.logged_at DESC, l.id DESC
        """,
        (user_id, start_day, end_day)
    ).fetchall()

    return all_rows(rows)


def get_daily_calories(conn, user_id, end_day, days=7):
    if isinstance(end_day, str):
        end_day = date.fromisoformat(end_day)

    start_day = end_day - timedelta(days=days - 1)

    rows = conn.execute(
        """
        SELECT log_date, SUM(calories) AS calories
        FROM food_logs
        WHERE user_id = ? AND log_date BETWEEN ? AND ?
        GROUP BY log_date
        """,
        (user_id, start_day.isoformat(), end_day.isoformat())
    )

    by_date = {
        row["log_date"]: row["calories"]
        for row in rows
    }

    return [
        {
            "date": (start_day + timedelta(days=i)).isoformat(),
            "calories": by_date.get(
                (start_day + timedelta(days=i)).isoformat(), 0
            )
        }
        for i in range(days)
    ]


def get_ai_accuracy(conn, user_id=None):
    sql = """
        SELECT COUNT(*) AS total,
               COALESCE(SUM(was_corrected = 0), 0) AS correct
        FROM food_logs
        WHERE prediction_id IS NOT NULL
    """

    params = ()

    if user_id is not None:
        sql += " AND user_id = ?"
        params = (user_id,)

    row = conn.execute(sql, params).fetchone()

    total = row["total"]
    correct = row["correct"]

    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else None
    }
def get_food_logs_summary(conn, user_id, day):
    return get_daily_totals(conn, user_id, day)


def get_food_log_count(conn, user_id):
    row = conn.execute(
        "SELECT COUNT(*) AS total FROM food_logs WHERE user_id = ?",
        (user_id,)
    ).fetchone()

    return row["total"]