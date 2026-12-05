from io import BytesIO
from starlette.concurrency import run_in_threadpool

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import JSONResponse

from backend.app.services.auth import get_current_user
from backend.app.core import config
from backend.app.database import repository
from backend.app.database.connection import get_db
from backend.app.services.gemini_food_recognizer import GeminiRecognitionError, recognize_foods

from services.image_processor import (
    load_image,
    ImageValidationError,
)
from services.calorie_calculator import PortionError, calculate


router = APIRouter(prefix="/api", tags=["Food Recognition"])


@router.post("/predict")
async def predict_food(
    request: Request,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    """Identify food in an uploaded image using the CLIP classifier."""

    # 1. Check whether the AI model is ready.
    classifier = getattr(request.app.state, "classifier", None)

    if classifier is None:
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "error": "AI food recognition model is not ready",
            },
        )

    # 2. Read the uploaded image with an 8 MB limit.
    contents = await file.read(config.MAX_CONTENT_LENGTH + 1)

    if len(contents) > config.MAX_CONTENT_LENGTH:
        return JSONResponse(
            status_code=413,
            content={
                "success": False,
                "error": "Image must be smaller than 8 MB",
            },
        )

    # 3. Validate and preprocess the image.
    try:
        image = load_image(
            BytesIO(contents),
            file.filename,
            config.ALLOWED_EXTENSIONS,
            config.MAX_IMAGE_PIXELS,
        )

        image.thumbnail((
            config.STORED_IMAGE_MAX_SIDE,
            config.STORED_IMAGE_MAX_SIDE,
        ))

    except ImageValidationError as exc:
        return JSONResponse(
            status_code=exc.status,
            content={
                "success": False,
                "error": str(exc),
            },
        )

    finally:
        await file.close()

    # 4. Run AI prediction.
    try:
        result = classifier.classify(image)

    except Exception:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "Food recognition failed. Please try again.",
            },
        )

    # 5. Return predictions.
    return {
        "success": True,
        "user_id": user["id"],
        "filename": file.filename,
        "is_food": result.is_food,
        "food_probability": result.food_probability,
        "level": result.level,
        "top3": [
            {
                "food_id": guess.food_id,
                "name": guess.name,
                "confidence": guess.confidence,
            }
            for guess in result.top3
        ],
        "suggestions": [
            {
                "food_id": guess.food_id,
                "name": guess.name,
                "confidence": guess.confidence,
            }
            for guess in result.suggestions
        ],
        "seconds": result.seconds,
    }


@router.post("/food/analyze")
async def analyze_food(
    file: UploadFile = File(...),
    conn=Depends(get_db),
    user=Depends(get_current_user),
):
    """Recognize meal items with Gemini; derive all nutrition from SQLite."""
    contents = await file.read(config.MAX_CONTENT_LENGTH + 1)
    if len(contents) > config.MAX_CONTENT_LENGTH:
        return JSONResponse(status_code=413, content={"success": False, "error": "Image must be smaller than 8 MB"})
    try:
        image = load_image(BytesIO(contents), file.filename, config.ALLOWED_EXTENSIONS, config.MAX_IMAGE_PIXELS)
        image.thumbnail((config.STORED_IMAGE_MAX_SIDE, config.STORED_IMAGE_MAX_SIDE))
    except ImageValidationError as exc:
        return JSONResponse(status_code=exc.status, content={"success": False, "error": str(exc)})
    finally:
        await file.close()

    foods = repository.get_all_foods(conn)
    try:
        result = await run_in_threadpool(recognize_foods, image, foods)
    except GeminiRecognitionError as exc:
        return JSONResponse(status_code=502, content={"success": False, "error": str(exc)})

    food_by_id = {food["id"]: food for food in foods}
    metadata = (
        "source_name", "source_record_id", "preparation_state", "verification_status",
        "reference_basis", "nutrition_method", "calories_per_100g", "protein_per_100g",
        "carbs_per_100g", "fat_per_100g", "fiber_per_100g",
    )
    for item in result["items"]:
        food = food_by_id.get(item.get("database_match_id"))
        item["nutrition"] = None
        item["database_food"] = None
        if food is None:
            continue
        item["database_food"] = {"id": food["id"], "name": food["name"], **{key: food.get(key) for key in metadata}}
        weight = item.get("estimated_total_weight_g")
        if weight is not None:
            try:
                item["nutrition"] = {"food": item["database_food"], **calculate(food, grams=weight)}
            except PortionError:
                item["estimated_total_weight_g"] = None
                item["estimated_weight_per_item_g"] = None

    return {"success": True, "user_id": user["id"], "filename": file.filename, **result}
