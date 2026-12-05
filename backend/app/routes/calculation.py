from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user

from services.calorie_calculator import calculate, PortionError

NUTRIENTS = ("calories", "protein", "carbs", "fat", "fiber")


router = APIRouter(prefix="/api", tags=["Calculation"])


@router.post("/calculate")
async def calculate_food(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Calculate calories and nutrients for a selected food portion."""

    # Read JSON request
    try:
        data = await request.json()
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": "Send the data as a JSON object",
            },
        )

    if not isinstance(data, dict):
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": "Send the data as a JSON object",
            },
        )

    # Validate food ID
    food_id = data.get("food_id")

    if isinstance(food_id, bool):
        food_id = None
    else:
        try:
            food_id = int(food_id)
        except (TypeError, ValueError, OverflowError):
            food_id = None

    if food_id is None:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": "food_id must be a valid integer",
            },
        )

    # Retrieve food from existing database
    food = repository.get_food(conn, food_id)

    if not food:
        return JSONResponse(
            status_code=404,
            content={
                "success": False,
                "error": "Food not found",
            },
        )

    # Calculate portion and nutrients
    try:
        result = calculate(
            food,
            quantity=data.get("quantity"),
            grams=data.get("grams"),
        )
    except PortionError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": str(exc),
            },
        )

    return {
        "success": True,
        "food": {
            "id": food["id"],
            "name": food["name"],
            "serving_unit": food["serving_unit"],
            "serving_grams": food["serving_grams"],
        },
        **result,
    }


@router.post("/calculate/batch")
async def calculate_food_batch(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Calculate SQLite nutrition for several corrected photo portions."""
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        data = None
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or not 1 <= len(items) <= 10:
        return JSONResponse(status_code=400, content={"success": False, "error": "Send between 1 and 10 foods"})

    results = []
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            return JSONResponse(status_code=400, content={"success": False, "error": f"Item {index} must be an object"})
        food_id = item.get("food_id")
        if isinstance(food_id, bool):
            food_id = None
        else:
            try:
                food_id = int(food_id)
            except (TypeError, ValueError, OverflowError):
                food_id = None
        food = repository.get_food(conn, food_id) if food_id is not None else None
        if food is None:
            return JSONResponse(status_code=404, content={"success": False, "error": f"Item {index}: Food not found"})
        try:
            nutrition = calculate(food, grams=item.get("grams"))
        except PortionError as exc:
            return JSONResponse(status_code=400, content={"success": False, "error": f"{food['name']}: {exc}"})
        results.append({"food_id": food["id"], "food_name": food["name"], **nutrition})

    totals = {
        key: round(sum(item[key] for item in results), 0 if key == "calories" else 1)
        for key in NUTRIENTS
    }
    return {"success": True, "items": results, "totals": totals}
