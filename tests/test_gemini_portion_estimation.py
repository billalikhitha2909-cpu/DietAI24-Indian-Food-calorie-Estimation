import json

import pytest

from backend.app.services import gemini_food_recognizer as recognizer
from services.calorie_calculator import calculate


FOODS = [
    {"id": 1, "name": "Idli", "ai_prompt": "a steamed rice cake"},
    {"id": 2, "name": "Medu Vada", "ai_prompt": "a fried lentil doughnut"},
    {"id": 3, "name": "Coconut Chutney", "ai_prompt": "coconut chutney"},
    {"id": 4, "name": "Vegetable Biryani", "ai_prompt": "vegetable biryani"},
]


class FakeClient:
    def __init__(self, text=None, error=None):
        self.text = text
        self.error = error
        self.models = self
        self.closed = False

    def generate_content(self, **_kwargs):
        if self.error:
            raise self.error
        return type("Response", (), {"text": self.text})()

    def close(self):
        self.closed = True


def run_fake(monkeypatch, payload):
    client = FakeClient(text=payload if isinstance(payload, str) else json.dumps(payload))
    monkeypatch.setattr(recognizer, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(recognizer.genai, "Client", lambda **_kwargs: client)
    return recognizer.recognize_foods(object(), FOODS), client


def test_counts_idlis_vadas_and_chutney_portion(monkeypatch):
    data, client = run_fake(monkeypatch, {
        "items": [
            {"name": "Idli", "count": 3, "estimated_total_weight_g": 150,
             "estimated_weight_per_item_g": 50, "weight_confidence": "medium",
             "database_match_id": 1, "confidence": .94},
            {"name": "Medu Vada", "count": 2, "estimated_total_weight_g": 110,
             "estimated_weight_per_item_g": 55, "database_match_id": 2, "confidence": .86},
            {"name": "Coconut Chutney", "count": None, "estimated_total_weight_g": 35,
             "estimated_weight_per_item_g": None, "database_match_id": 3, "confidence": .82},
        ],
        "has_unidentified_foods": False,
    })

    assert [(item["count"], item["estimated_total_weight_g"]) for item in data["items"]] == [
        (3, 150), (2, 110), (None, 35),
    ]
    assert data["items"][0]["estimated_weight_per_item_g"] == 50
    assert data["items"][2]["estimated_weight_per_item_g"] is None
    assert data["items"][0]["database_match_id"] == 1
    assert client.closed


def test_mixed_biryani_and_multiple_foods_do_not_force_piece_counts(monkeypatch):
    data, _ = run_fake(monkeypatch, {
        "items": [
            {"name": "Vegetable Biryani", "count": None, "estimated_total_weight_g": 260,
             "estimated_weight_per_item_g": 4, "database_match_id": 4},
            {"name": "Unknown curry", "count": None, "estimated_total_weight_g": 120,
             "database_match_id": 9000},
        ],
        "has_unidentified_foods": True,
    })
    biryani, unmatched = data["items"]
    assert biryani["count"] is None
    assert biryani["estimated_weight_per_item_g"] is None
    assert unmatched["database_match_id"] is None
    assert unmatched["database_match_name"] is None
    assert data["has_unidentified_foods"] is True


@pytest.mark.parametrize("bad_weight", [0, -5, 3001, "bad", "NaN", True, None])
def test_invalid_or_missing_weights_fall_back_to_manual_entry(monkeypatch, bad_weight):
    data, _ = run_fake(monkeypatch, {
        "items": [{"name": "Idli", "count": 3, "estimated_total_weight_g": bad_weight,
                   "estimated_weight_per_item_g": None, "database_match_id": 1}],
    })
    item = data["items"][0]
    assert item["estimated_total_weight_g"] is None
    assert item["estimated_weight_per_item_g"] is None
    assert item["weight_confidence"] == "low"


def test_bad_count_is_not_used_and_duplicate_food_is_not_counted_twice(monkeypatch):
    data, _ = run_fake(monkeypatch, {
        "items": [
            {"name": "Idli", "count": True, "estimated_total_weight_g": 120, "database_match_id": 1},
            {"name": "Idli", "count": 3, "estimated_total_weight_g": 120, "database_match_id": 1},
        ],
    })
    assert len(data["items"]) == 1
    assert data["items"][0]["count"] is None


def test_unknown_food_returns_no_invented_identity(monkeypatch):
    data, _ = run_fake(monkeypatch, {"items": [], "has_unidentified_foods": True})
    assert data["items"] == []
    assert data["has_unidentified_foods"] is True


def test_malformed_json_is_a_handled_recognition_error(monkeypatch):
    client = FakeClient(text="not-json")
    monkeypatch.setattr(recognizer, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(recognizer.genai, "Client", lambda **_kwargs: client)
    with pytest.raises(recognizer.GeminiRecognitionError, match="Food recognition failed"):
        recognizer.recognize_foods(object(), FOODS)


def test_gemini_api_failure_is_a_handled_recognition_error(monkeypatch):
    client = FakeClient(error=RuntimeError("network down"))
    monkeypatch.setattr(recognizer, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(recognizer.genai, "Client", lambda **_kwargs: client)
    with pytest.raises(recognizer.GeminiRecognitionError, match="Food recognition failed"):
        recognizer.recognize_foods(object(), FOODS)


def test_weight_edit_recalculates_only_from_database_food_values():
    food = {
        "name": "Idli", "serving_grams": 40,
        "calories_per_100g": 146, "protein_per_100g": 4.5,
        "carbs_per_100g": 30, "fat_per_100g": 0.7, "fiber_per_100g": 1.5,
    }
    initial = calculate(food, grams=150)
    corrected = calculate(food, grams=180)
    assert initial["calories"] == 219
    assert corrected["calories"] == 263
    assert corrected["protein"] == 8.1


