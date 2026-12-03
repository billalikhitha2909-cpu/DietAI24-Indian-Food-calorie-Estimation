from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user

from services.calorie_calculator import daily_summary


router = APIRouter(prefix="/api", tags=["Dashboard"])


def error_response(message, status_code=400):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": message,
        },
    )


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(
            "date must be in YYYY-MM-DD format"
        ) from None


def rounded(totals):
    return {
        key: round(value, 1)
        for key, value in totals.items()
    }


def log_json(log):
    return {
        "id": log["id"],
        "food_id": log["food_id"],
        "food": log["food_name"],
        "meal_type": log["meal_type"],
        "quantity": log["quantity"],
        "serving_unit": log["serving_unit"],
        "serving_grams": log["serving_grams"],
        "grams": log["grams"],
        "calories": log["calories"],
        "protein": log["protein"],
        "carbs": log["carbs"],
        "fat": log["fat"],
        "fiber": log["fiber"],
        "image_url": None,
        "ai_guess": log["ai_guess"],
        "was_corrected": bool(log["was_corrected"]),
        "log_date": log["log_date"],
        "logged_at": log["logged_at"],
    }


@router.get("/dashboard")
def dashboard(
    selected_date: str = Query(None, alias="date"),
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    try:
        day = parse_date(selected_date) if selected_date else date.today()
    except ValueError as exc:
        return error_response(str(exc))

    # Get nutrition totals for the selected day.
    totals = repository.get_daily_totals(
        conn,
        user["id"],
        day,
    )

    # Calculate calorie goal, remaining calories and energy split.
    summary = daily_summary(
        totals,
        user["daily_calorie_goal"],
    )

    # Get calories grouped by meal type.
    by_meal_type = repository.get_calories_by_meal_type(
        conn,
        user["id"],
        day,
    )

    # Get calorie consumption for the last seven days.
    last_7_days = repository.get_daily_calories(
        conn,
        user["id"],
        day,
    )

    # Get food logs for the selected day.
    meals = repository.get_logs(
        conn,
        user["id"],
        day,
        day,
    )

    return {
        "success": True,
        "date": day.isoformat(),
        "meals_count": totals["meals_count"],
        "totals": rounded({
            key: totals[key]
            for key in ("protein", "carbs", "fat", "fiber")
        }),
        "by_meal_type": rounded(by_meal_type),
        "last_7_days": [
            {
                "date": item["date"],
                "calories": round(item["calories"]),
            }
            for item in last_7_days
        ],
        "meals": [
            log_json(log)
            for log in meals
        ],
        **summary,
    }