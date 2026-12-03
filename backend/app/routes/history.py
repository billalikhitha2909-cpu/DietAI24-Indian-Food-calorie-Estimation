from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user


router = APIRouter(prefix="/api", tags=["Food History"])

MAX_HISTORY_DAYS = 31


def error_response(message, status_code=400):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": message,
        },
    )


def parse_date(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"{field} must be a date like 2026-10-02"
        ) from None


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


@router.get("/history")
def history(
    start: str = Query(None, alias="from"),
    end: str = Query(None, alias="to"),
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    today = date.today()

    try:
        end_day = parse_date(end, "to") if end else today

        start_day = (
            parse_date(start, "from")
            if start
            else end_day - timedelta(days=6)
        )

        if start_day > end_day:
            return error_response(
                "'from' must be on or before 'to'"
            )

        if (end_day - start_day).days >= MAX_HISTORY_DAYS:
            return error_response(
                f"Choose at most {MAX_HISTORY_DAYS} days"
            )

    except ValueError as exc:
        return error_response(str(exc))

    logs = repository.get_logs(
        conn,
        user["id"],
        start_day,
        end_day,
    )

    return {
        "success": True,
        "from": start_day.isoformat(),
        "to": end_day.isoformat(),
        "logs": [
            log_json(log)
            for log in logs
        ],
    }