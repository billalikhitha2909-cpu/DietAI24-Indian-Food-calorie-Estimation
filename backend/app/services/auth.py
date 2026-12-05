import re
import sqlite3
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer

from backend.app.core.config import DEFAULT_CALORIE_GOAL
from backend.app.core.config import AUTH_COOKIE_SECURE, AUTH_COOKIE_SAMESITE
from backend.app.database.connection import get_db
from backend.app.database import repository


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def generate_password_hash(password):
    salt = secrets.token_urlsafe(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600_000)
    return f"pbkdf2:sha256:600000${salt}${digest.hex()}"


def check_password_hash(encoded, password):
    """Verify persisted PBKDF2 and scrypt password hashes."""
    try:
        method, salt, expected_hex = encoded.split("$", 2)
        expected = bytes.fromhex(expected_hex)
        raw = password.encode()
        if method.startswith("pbkdf2:"):
            _, digest_name, iterations = method.split(":", 2)
            actual = hashlib.pbkdf2_hmac(digest_name, raw, salt.encode(), int(iterations), dklen=len(expected))
        elif method.startswith("scrypt:"):
            _, n, r, p = method.split(":", 3)
            actual = hashlib.scrypt(raw, salt=salt.encode(), n=int(n), r=int(r), p=int(p), dklen=len(expected))
        else:
            return False
        return hmac.compare_digest(actual, expected)
    except (AttributeError, TypeError, ValueError, OverflowError):
        return False

# Set JWT_SECRET as an environment variable before deployment.
JWT_SECRET = __import__("os").environ.get(
    "JWT_SECRET",
    "development-only-change-this-secret"
)

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

COOKIE_NAME = "access_token"

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
    auto_error=False
)


def register_user(conn, name, email, password):
    name = (name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    errors = []

    if not 2 <= len(name) <= 60:
        errors.append("Name must be 2 to 60 characters")

    if len(email) > 120 or not EMAIL_PATTERN.match(email):
        errors.append("Enter a valid email address")

    if not 8 <= len(password) <= 200:
        errors.append("Password must be at least 8 characters")

    if errors:
        return None, errors

    try:
        user_id = repository.create_user(
            conn,
            name,
            email,
            generate_password_hash(password),
            DEFAULT_CALORIE_GOAL
        )

    except sqlite3.IntegrityError:
        return None, ["An account with this email already exists"]

    return user_id, []


def check_login(conn, email, password):
    user = repository.get_user_by_email(
        conn,
        (email or "").strip().lower()
    )

    if user and check_password_hash(
        user["password_hash"],
        password or ""
    ):
        return user

    return None


def create_access_token(user_id):
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expires
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


def set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite=AUTH_COOKIE_SAMESITE,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/"
    )


def clear_auth_cookie(response: Response):
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        samesite=AUTH_COOKIE_SAMESITE
    )


def get_current_user(
    request: Request,
    conn=Depends(get_db)
):
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in first"
        )

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = int(payload["sub"])

    except (JWTError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token"
        )

    user = repository.get_user(conn, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found"
        )

    return user
