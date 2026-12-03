from io import BytesIO

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import JSONResponse

from backend.app.services.auth import get_current_user
from backend.app.core import config

from services.image_processor import (
    load_image,
    ImageValidationError,
)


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