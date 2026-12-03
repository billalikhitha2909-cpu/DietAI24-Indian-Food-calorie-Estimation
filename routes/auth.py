from fastapi import APIRouter, Depends, HTTPException, Response, status

from backend.app.database.connection import get_db
from backend.app.database import repository
from backend.app.schemas.auth import RegisterRequest, LoginRequest
from backend.app.services.auth import (
    register_user,
    check_login,
    create_access_token,
    set_auth_cookie,
    clear_auth_cookie,
    get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register")
def register(data: RegisterRequest, conn=Depends(get_db)):
    user_id, errors = register_user(
        conn,
        data.name,
        data.email,
        data.password
    )

    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=errors
        )

    return {
        "success": True,
        "message": "Account created successfully",
        "user_id": user_id
    }


@router.post("/login")
def login(data: LoginRequest, response: Response, conn=Depends(get_db)):
    user = check_login(conn, data.email, data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token(user["id"])
    set_auth_cookie(response, token)

    return {
        "success": True,
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "daily_calorie_goal": user["daily_calorie_goal"]
        }
    }


@router.get("/me")
def get_me(user=Depends(get_current_user)):
    return {
        "success": True,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "daily_calorie_goal": user["daily_calorie_goal"]
        }
    }


@router.post("/logout")
def logout(response: Response):
    clear_auth_cookie(response)

    return {
        "success": True,
        "message": "Logged out successfully"
    }