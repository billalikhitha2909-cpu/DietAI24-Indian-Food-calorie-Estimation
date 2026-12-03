from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user

from services.calorie_calculator import (
    calculate,
    daily_summary,
    PortionError,
)


router = APIRouter(prefix="/api", tags=["Food Logging"])


def error_response(message, status_code=400):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": message,
        },
    )


async def read_json(request):
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        return None

    return data if isinstance(data, dict) else None


def check_meal_type(meal_type):
    if meal_type not in repository.MEAL_TYPES:
        raise ValueError(
            "meal_type must be one of: "
            + ", ".join(repository.MEAL_TYPES)
        )

    return meal_type


@router.put("/food-log/{log_id}")
async def update_food_log(
    log_id: int,
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    data = await read_json(request)

    if data is None:
        return error_response("Send the data as a JSON object")

    # Find the meal and verify that it belongs to the logged-in user.
    log = repository.get_log(conn, log_id, user["id"])

    if log is None:
        return error_response("Meal not found", 404)

    try:
        meal_type = check_meal_type(
            data.get("meal_type", log["meal_type"])
        )

        if data.get("quantity") is None and data.get("grams") is None:
            return error_response("Send either quantity or grams")

        food = repository.get_food(conn, log["food_id"])

        if food is None:
            return error_response("Food not found", 404)

        # Recalculate nutrition on the server.
        result = calculate(
            food,
            quantity=data.get("quantity"),
            grams=data.get("grams"),
        )

    except PortionError as exc:
        return error_response(str(exc))

    except ValueError as exc:
        return error_response(str(exc))

    nutrients = {
        key: result[key]
        for key in ("calories", "protein", "carbs", "fat", "fiber")
    }

    # Update the existing food log.
    repository.update_food_log(
        conn,
        log_id,
        user["id"],
        meal_type,
        result["grams"],
        nutrients,
        quantity=result["quantity"],
    )

    # Recalculate the daily totals.
    totals = repository.get_daily_totals(
        conn,
        user["id"],
        log["log_date"],
    )

    summary = daily_summary(
        totals,
        user["daily_calorie_goal"],
    )

    return {
        "success": True,
        "log_id": log_id,
        "nutrition": result,
        "meal_type": meal_type,
        "day": {
            key: summary[key]
            for key in ("consumed", "goal", "remaining")
        },
    }


@router.delete("/food-log/{log_id}")
def delete_food_log(
    log_id: int,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    # Delete only if the meal belongs to the logged-in user.
    deleted = repository.delete_food_log(
        conn,
        log_id,
        user["id"],
    )

    if not deleted:
        return error_response("Meal not found", 404)

    return {
        "success": True,
        "message": "Food log deleted successfully",
    }