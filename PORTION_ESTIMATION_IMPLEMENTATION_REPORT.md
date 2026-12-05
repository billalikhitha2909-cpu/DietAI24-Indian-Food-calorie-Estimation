# Portion Estimation Feature Notes

The React food recognition screen displays distinct foods with uncertain counts and total weight estimates, allows corrections, previews nutrition from SQLite catalog matches, and saves included foods in a batch.

Gemini provides food identity and portion estimates only. The FastAPI service validates the photo and model output; it calculates nutrients from stored per-100-gram values. Unmatched items stay visible with nutrition unavailable until the user selects an appropriate catalog record.

The Gemini recognition service is `backend/app/services/gemini_food_recognizer.py`, exposed through `POST /api/food/analyze`. Portion recalculation uses `POST /api/calculate/batch`; saved meals use `POST /api/food-log/batch`.

Prior verification results in older revisions are historical and do not confirm the current FastAPI cleanup. No tests or services were run as part of this backend correction.
