from datetime import date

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

NUTRIENT_KEYS = ("calories", "protein", "carbs", "fat", "fiber")
MAX_MEAL_ITEMS = 10


def error_response(message, status_code=400):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": message,
        },
    )


async def json_body(request):
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        return None

    return data if isinstance(data, dict) else None


def to_int(value, field):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a whole number")

    try:
        return int(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a whole number") from None


def get_food_or_none(conn, food_id):
    food_id = to_int(food_id, "food_id")
    food = repository.get_food(conn, food_id)

    return food


def check_meal_type(meal_type):
    if meal_type not in repository.MEAL_TYPES:
        raise ValueError(
            "meal_type must be one of: "
            + ", ".join(repository.MEAL_TYPES)
        )

    return meal_type


def get_prediction_or_none(conn, prediction_id, user):
    if prediction_id is None:
        return None

    prediction_id = to_int(prediction_id, "prediction_id")

    prediction = repository.get_prediction(
        conn,
        prediction_id,
        user["id"],
    )

    if prediction is None:
        raise LookupError("Prediction not found")

    return prediction


def today_summary(conn, user):
    totals = repository.get_daily_totals(
        conn,
        user["id"],
        date.today(),
    )

    summary = daily_summary(
        totals,
        user["daily_calorie_goal"],
    )

    return {
        key: summary[key]
        for key in ("consumed", "goal", "remaining")
    }


@router.post("/food-log")
async def add_food_log(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Save one food entry after recalculating its nutrition."""

    data = await json_body(request)

    if data is None:
        return error_response("Send the data as a JSON object")

    try:
        food = get_food_or_none(conn, data.get("food_id"))

        if food is None:
            return error_response("Food not found", 404)

        meal_type = check_meal_type(data.get("meal_type"))

        result = calculate(
            food,
            quantity=data.get("quantity"),
            grams=data.get("grams"),
        )

        prediction = get_prediction_or_none(
            conn,
            data.get("prediction_id"),
            user,
        )

    except PortionError as exc:
        return error_response(str(exc))

    except ValueError as exc:
        return error_response(str(exc))

    except LookupError as exc:
        return error_response(str(exc), 404)

    was_corrected = (
        prediction is not None
        and prediction["predicted_food_id"] != food["id"]
    )

    nutrients = {
        key: result[key]
        for key in NUTRIENT_KEYS
    }

    log_id = repository.add_food_log(
        conn,
        user["id"],
        food["id"],
        meal_type,
        result["grams"],
        nutrients,
        quantity=result["quantity"],
        prediction_id=prediction["id"] if prediction else None,
        was_corrected=was_corrected,
    )

    return JSONResponse(
        status_code=201,
        content={
            "success": True,
            "log_id": log_id,
            "nutrition": result,
            "today": today_summary(conn, user),
        },
    )


@router.post("/food-log/batch")
async def add_food_logs(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Save multiple foods together as one meal."""

    data = await json_body(request)

    if data is None:
        return error_response("Send the data as a JSON object")

    try:
        meal_type = check_meal_type(data.get("meal_type"))

        items = data.get("items")

        if not isinstance(items, list) or not items:
            return error_response(
                "items must be a list with at least one food"
            )

        if len(items) > MAX_MEAL_ITEMS:
            return error_response(
                f"Save at most {MAX_MEAL_ITEMS} foods at once"
            )

        prediction = get_prediction_or_none(
            conn,
            data.get("prediction_id"),
            user,
        )

        entries = []
        saved = []

        for number, item in enumerate(items, start=1):

            if not isinstance(item, dict):
                return error_response(
                    f"Item {number} must be an object with food_id and quantity or grams"
                )

            food = get_food_or_none(conn, item.get("food_id"))

            if food is None:
                return error_response(
                    f"Item {number}: Food not found",
                    404,
                )

            try:
                result = calculate(
                    food,
                    quantity=item.get("quantity"),
                    grams=item.get("grams"),
                )
            except PortionError as exc:
                return error_response(f"{food['name']}: {exc}")

            entries.append({
                "food_id": food["id"],
                "grams": result["grams"],
                "quantity": result["quantity"],
                "nutrients": {
                    key: result[key]
                    for key in NUTRIENT_KEYS
                },
                "was_corrected": (
                    prediction is not None
                    and prediction["predicted_food_id"] != food["id"]
                ),
            })

            saved.append({
                "food": {
                    "id": food["id"],
                    "name": food["name"],
                },
                **result,
            })

    except ValueError as exc:
        return error_response(str(exc))

    except LookupError as exc:
        return error_response(str(exc), 404)

    # Save only after every item has passed validation.
    log_ids = repository.add_food_logs(
        conn,
        user["id"],
        meal_type,
        entries,
        prediction_id=prediction["id"] if prediction else None,
    )

    totals = {
        key: round(sum(item[key] for item in saved), 1)
        for key in NUTRIENT_KEYS
    }

    return JSONResponse(
        status_code=201,
        content={
            "success": True,
            "log_ids": log_ids,
            "items": saved,
            "totals": totals,
            "today": today_summary(conn, user),
        },
    )