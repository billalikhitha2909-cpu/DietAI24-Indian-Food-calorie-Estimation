import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user

from services.calorie_calculator import validate_custom_food


router = APIRouter(prefix="/api/foods", tags=["Foods"])


def food_json(food):
    """Return only the food fields needed by the frontend."""

    keys = (
        "id",
        "name",
        "category",
        "serving_unit",
        "serving_grams",
        "calories_per_100g",
        "protein_per_100g",
        "carbs_per_100g",
        "fat_per_100g",
        "fiber_per_100g",
        "is_custom",
        "source",
    )

    return {key: food[key] for key in keys}


@router.get("")
def list_foods(
    q: str = "",
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """List all foods or search foods by name."""

    query = q.strip()[:80]

    foods = (
        repository.search_foods(conn, query)
        if query
        else repository.get_all_foods(conn)
    )

    return {
        "success": True,
        "foods": [food_json(food) for food in foods],
    }


@router.get("/recent")
def recent_foods(
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Return the user's eight most recently logged foods."""

    foods = repository.get_recent_foods(conn, user["id"])

    return {
        "success": True,
        "foods": [food_json(food) for food in foods],
    }


@router.post("")
def add_food(
    data: dict,
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Add a custom food."""

    food, errors = validate_custom_food(data)

    if errors:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": errors[0],
                "errors": errors,
            },
        )

    try:
        food_id = repository.add_custom_food(
            conn,
            food,
            user["id"],
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A food with this name already exists",
        ) from None

    saved = repository.get_food(conn, food_id)

    # The classifier will be connected here when we migrate
    # the AI model and its application lifespan.

    return JSONResponse(
        status_code=201,
        content={
            "success": True,
            "food": food_json(saved),
        },
    )