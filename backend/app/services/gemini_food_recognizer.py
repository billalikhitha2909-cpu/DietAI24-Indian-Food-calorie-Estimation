
import json
import logging
import math
import os
import re

# Some managed Windows environments set SSLKEYLOGFILE to a protected proxy
# path. Python's SSL context initialization then raises PermissionError while
# aiohttp (used by google-genai) is imported. TLS key logging is diagnostic
# only, so remove that unusable override for this process.
os.environ.pop("SSLKEYLOGFILE", None)

from google import genai
from google.genai.errors import APIError
from google.genai import types

from backend.app.core.config import GEMINI_API_KEY


logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_FALLBACK_MODEL = "gemini-3.1-flash-lite"


class GeminiRecognitionError(Exception):
    """Raised when Gemini food recognition fails."""


def build_food_catalog(foods):
    """Prepare existing database foods for Gemini matching."""

    return [
        {
            "id": food["id"],
            "name": food["name"],
            "description": food["ai_prompt"],
            "preparation_state": food.get("preparation_state", "unspecified"),
            "record_type": food.get("record_type", "unspecified"),
        }
        for food in foods
    ]


def build_prompt(foods):
    """Create instructions for identifying and matching visible foods."""

    catalog = build_food_catalog(foods)

    return f"""
You are an AI food recognition assistant for an Indian food calorie counter.

Analyze the supplied food photograph carefully.

TASKS:

1. Identify every clearly visible food item.
2. Identify main dishes, side dishes, sauces, chutneys and accompaniments.
3. Identify visible garnishes separately when they are recognizable.
4. Do not invent food items.
5. Do not count the same food twice.
6. Estimate visible portion weight for each identified food in grams, but do
   not estimate any nutrition values or calories. Describe the weight as an
   uncertain image-based estimate, never as measured or exact.
7. Do not assume that separate containers always contain different foods.
8. Count individual pieces only where meaningful (such as idlis or vadas).
   For bowls, sauces, rice, curry and mixed dishes use null count and null
   weight per item. Do not count ingredients within a prepared dish separately.
9. Be conservative: if the food identity is unclear, say so. Recognition is
   uncertain and you must not imply that every food can be identified.

DATABASE MATCHING:

Match each identified food against the existing database below.

You may select a database ID only when the food is a reasonable match.
If there is no suitable match, return null.
Preparation must also match: never use a raw ingredient record as the nutrition
match for a cooked or mixed dish (for example raw rice is not biryani).

Existing food database:

{json.dumps(catalog, ensure_ascii=False, indent=2)}

RETURN FORMAT:

Return valid JSON only, using this structure:

{{
    "items": [
        {{
            "name": "Dosa",
            "description": "A thin savory South Indian crepe",
            "confidence": 0.91,
            "role": "main",
            "count": 2,
            "count_uncertain": false,
            "count_confidence": "medium",
            "estimated_total_weight_g": 180,
            "estimated_weight_per_item_g": 90,
            "weight_confidence": "low",
            "weight_note": "Two visible dosas; size is uncertain",
            "database_match_id": 39,
            "database_match_name": "Plain Dosa"
        }},
        {{
            "name": "Sambar",
            "description": "South Indian lentil and vegetable stew",
            "confidence": 0.78,
            "role": "accompaniment",
            "count": null,
            "count_uncertain": false,
            "count_confidence": null,
            "estimated_total_weight_g": 100,
            "estimated_weight_per_item_g": null,
            "weight_confidence": "low",
            "weight_note": "Estimated from visible bowl portion",
            "database_match_id": 21,
            "database_match_name": "Sambar"
        }}
    ],
    "has_unidentified_foods": false
}}

Allowed role values:
- main
- accompaniment
- sauce
- garnish
- beverage
- other

IMPORTANT:
- Return only foods actually visible in the photograph.
- Include confidence from 0.0 to 1.0 for how certain you are about the food's
  identity. This is an AI estimate, not a calibrated probability.
- Count only separately distinguishable pieces; otherwise use null. Weight
  estimates must be plausible whole grams based on visible amount and scale cues.
- Set count_uncertain=true when pieces overlap, are partly hidden, or the count
  is otherwise doubtful. Use count_confidence low/medium/high for a count, and
  null when count is not applicable.
- Per-item weight is only valid when count is meaningful and must agree with
  the total weight. Use null when the image is insufficient; favor low weight
  confidence without a reliable scale reference.
- Set has_unidentified_foods=true when visible food cannot be named; do not
  invent a food name to fill a result.
- Use null for unmatched database IDs and names.
- Never invent database IDs.
- Do not return segmentation masks or pretend that segmentation was performed.
- Return an empty items array if no food is visible.
"""


def recognize_foods(image, foods):
    """
    Recognize multiple foods in an RGB PIL image.

    Args:
        image: RGB PIL Image.
        foods: Existing food records retrieved from SQLite.

    Returns:
        Dictionary containing recognized food items.
    """

    if not GEMINI_API_KEY:
        raise GeminiRecognitionError(
            "Gemini API key is not configured."
        )

    if image is None:
        raise GeminiRecognitionError(
            "No image was provided."
        )

    if not foods:
        raise GeminiRecognitionError(
            "Food database is empty."
        )

    client = None

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        request = {
            "contents": [build_prompt(foods), image],
            "config": types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        }
        model_used = GEMINI_MODEL
        try:
            response = client.models.generate_content(
                model=model_used,
                **request,
            )
        except APIError as exc:
            if exc.code != 503:
                raise

            logger.warning(
                "Gemini model %s is unavailable; retrying with %s",
                GEMINI_MODEL,
                GEMINI_FALLBACK_MODEL,
            )
            model_used = GEMINI_FALLBACK_MODEL
            try:
                response = client.models.generate_content(
                    model=model_used,
                    **request,
                )
            except APIError as fallback_error:
                if fallback_error.code == 503:
                    raise GeminiRecognitionError(
                        "The recognition service is temporarily busy. Please wait a moment and try again."
                    ) from fallback_error
                raise

        if not response.text:
            raise GeminiRecognitionError(
                "Gemini returned an empty response."
            )

        result = json.loads(response.text)

        if not isinstance(result, dict):
            raise GeminiRecognitionError(
                "Gemini returned an invalid response structure."
            )

        items = result.get("items")

        if not isinstance(items, list):
            raise GeminiRecognitionError(
                "Gemini response does not contain a valid items list."
            )

        # Only allow database IDs that actually exist.
        valid_foods = {
            food["id"]: food
            for food in foods
        }

        validated_items = []
        seen_foods = set()

        for item in items:
            if not isinstance(item, dict):
                continue

            name = item.get("name")

            if not isinstance(name, str) or not name.strip():
                continue

            food_id = item.get("database_match_id")
            if isinstance(food_id, bool):
                food_id = None
            else:
                try:
                    food_id = int(food_id) if food_id is not None else None
                except (TypeError, ValueError, OverflowError):
                    food_id = None
            matched_food = valid_foods.get(food_id)

            if matched_food is None:
                food_id = None
                matched_name = None
            else:
                matched_name = matched_food["name"]

            role = item.get("role", "other")

            if role not in {
                "main",
                "accompaniment",
                "sauce",
                "garnish",
                "beverage",
                "other",
            }:
                role = "other"

            try:
                confidence = float(item.get("confidence", 0))
            except (TypeError, ValueError):
                confidence = 0.0
            if not 0 <= confidence <= 1:
                confidence = 0.0

            raw_count = item.get("count")
            count = raw_count
            if isinstance(count, bool):
                count = None
            elif isinstance(count, int) and 1 <= count <= 100:
                count = int(count)
            elif isinstance(count, float) and math.isfinite(count) and int(count) == count and 1 <= count <= 100:
                count = int(count)
            else:
                count = None
            count_uncertain = item.get("count_uncertain", raw_count is not None and count is None)
            if not isinstance(count_uncertain, bool):
                count_uncertain = True
            count_confidence = item.get("count_confidence")
            if count_confidence not in {"low", "medium", "high"}:
                count_confidence = "low" if count is not None else None
            if count is None:
                count_confidence = None

            total_weight = _valid_weight(item.get("estimated_total_weight_g"))
            per_item_weight = _valid_weight(item.get("estimated_weight_per_item_g"))
            if count is None:
                per_item_weight = None
            elif total_weight is None and per_item_weight is not None:
                total_weight = _valid_weight(per_item_weight * count)
            if total_weight is not None and count is not None:
                per_item_weight = round(total_weight / count)
            elif total_weight is None:
                per_item_weight = None

            weight_confidence = item.get("weight_confidence")
            if weight_confidence not in {"low", "medium", "high"}:
                weight_confidence = "low"
            if total_weight is None:
                weight_confidence = "low"

            identity_key = food_id if food_id is not None else re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
            if identity_key in seen_foods:
                continue
            seen_foods.add(identity_key)

            validated_items.append({
                "name": name.strip(),
                "description": str(
                    item.get("description", "")
                ).strip(),
                "role": role,
                "confidence": confidence,
                "database_match_id": food_id,
                "database_match_name": matched_name,
                "count": count,
                "count_uncertain": count_uncertain,
                "count_confidence": count_confidence,
                "estimated_total_weight_g": total_weight,
                "estimated_weight_per_item_g": per_item_weight,
                "weight_confidence": weight_confidence,
                "weight_note": str(item.get("weight_note", "")).strip()[:240],
            })

        has_unidentified_foods = result.get("has_unidentified_foods", False)
        if not isinstance(has_unidentified_foods, bool):
            has_unidentified_foods = False

        return {
            "success": True,
            "model": model_used,
            "items": validated_items,
            "total_items": len(validated_items),
            "has_unidentified_foods": has_unidentified_foods,
        }

    except GeminiRecognitionError:
        raise

    except APIError as exc:
        logger.exception("Gemini API request failed (%s)", exc.code)
        if exc.code == 429:
            message = "The recognition service has reached its request limit. Please try again later."
        elif exc.code == 503:
            message = "The recognition service is temporarily busy. Please wait a moment and try again."
        else:
            message = "The recognition service could not process this image. Please try again shortly."
        raise GeminiRecognitionError(message) from exc

    except Exception as exc:
        logger.exception("Gemini food recognition failed")

        raise GeminiRecognitionError(
            "Food recognition failed. Please try again."
        ) from exc

    finally:
        if client is not None:
            client.close()


def _valid_weight(value):
    """Return a plausible whole-gram estimate or None for manual entry."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        weight = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(weight) or not 1 <= weight <= 3000:
        return None
    return int(round(weight))

