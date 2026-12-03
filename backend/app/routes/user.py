from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.services.auth import get_current_user


router = APIRouter(prefix="/api", tags=["User Settings"])


def error_response(message, status_code=400):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": message,
        },
    )


@router.put("/user/goal")
async def update_goal(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        return error_response("Send valid JSON data")

    if not isinstance(data, dict):
        return error_response("Send the data as a JSON object")

    goal = data.get("daily_calorie_goal")

    if isinstance(goal, bool) or not isinstance(goal, int):
        return error_response("daily_calorie_goal must be an integer")

    if not 800 <= goal <= 5000:
        return error_response(
            "The daily goal must be between 800 and 5000 kcal"
        )

    repository.update_calorie_goal(
        conn,
        user["id"],
        goal,
    )

    return {
        "success": True,
        "daily_calorie_goal": goal,
    }


@router.put("/user/profile")
async def update_profile(
    request: Request,
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        return error_response("Send valid JSON data")

    if not isinstance(data, dict):
        return error_response("Send the data as a JSON object")

    name = data.get("name")

    if not isinstance(name, str):
        return error_response("Name must be text")

    name = name.strip()

    if not name:
        return error_response("Name cannot be empty")

    if len(name) > 100:
        return error_response("Name cannot exceed 100 characters")

    goal = data.get("daily_calorie_goal")

    if isinstance(goal, bool) or not isinstance(goal, int):
        return error_response("Daily calorie goal must be an integer")

    if not 800 <= goal <= 5000:
        return error_response(
            "The daily goal must be between 800 and 5000 kcal"
        )

    conn.execute(
        """
        UPDATE users
        SET name = ?, daily_calorie_goal = ?
        WHERE id = ?
        """,
        (name, goal, user["id"]),
    )

    conn.commit()

    return {
        "success": True,
        "message": "Profile updated successfully",
        "user": {
            "id": user["id"],
            "name": name,
            "email": user["email"],
            "daily_calorie_goal": goal,
        },
    }