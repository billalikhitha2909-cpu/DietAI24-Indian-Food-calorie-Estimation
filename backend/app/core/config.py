from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / "backend" / ".env")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "instance" / "food_calorie.db"))

UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", BASE_DIR / "instance" / "uploads"))

FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true"
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "lax").lower()
LOAD_CLIP = os.getenv("LOAD_CLIP", "true").lower() == "true"

MODEL_CACHE_DIR = BASE_DIR / "models"

MODEL_NAME = "openai/clip-vit-base-patch32"

MAX_CONTENT_LENGTH = 8 * 1024 * 1024

MAX_IMAGE_PIXELS = 40_000_000

STORED_IMAGE_MAX_SIDE = 1024

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

FOOD_GATE_THRESHOLD = 0.50

HIGH_CONFIDENCE = 0.60

LOW_CONFIDENCE = 0.30

SUGGESTION_MIN_CONFIDENCE = 0.04

MAX_SUGGESTIONS = 8

DEFAULT_CALORIE_GOAL = 2000
UNUSED_PHOTO_MAX_AGE_HOURS = 24

CLEANUP_INTERVAL_SECONDS = 3600
