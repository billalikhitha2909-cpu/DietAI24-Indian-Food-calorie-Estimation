# Project Context

## Current architecture

- **Frontend:** React, React Router, Vite, CSS, and Lucide icons in `frontend/`.
- **Backend:** FastAPI application in `backend/app/main.py`, served by Uvicorn on port 8081.
- **Authentication:** JWT in an HTTP-only cookie; FastAPI dependencies enforce authenticated routes.
- **Database:** SQLite at `instance/food_calorie.db`; repository operations are in `backend/app/database/repository.py` and connections in `backend/app/database/connection.py`.
- **Recognition:** Gemini analyzes multiple foods and estimates visible portions; optional CLIP classifies a single image. Nutrient values are always sourced from SQLite records.
- **Nutrition:** `services/calorie_calculator.py` calculates portions and nutrient totals from per-100-gram catalog values.
- **Database setup:** `database/setup.py` initializes schema and fills missing catalog rows at FastAPI startup, preserving existing records.

## Request flow

1. The React app uploads a photo or sends nutrition and meal-log requests to `http://localhost:8081/api`.
2. FastAPI validates the request and checks the JWT cookie when authentication is required.
3. Gemini or CLIP provides food identity estimates. The client can correct matches and portions.
4. Nutrition calculations use SQLite catalog values, never model-generated nutrients.
5. Meal logs are saved in SQLite and used by dashboard, profile, and history endpoints.

## Start the project

Run the API from the project root:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081 --reload
```

Then start the frontend in another terminal:

```powershell
cd frontend
npm run dev
```

`GEMINI_API_KEY` belongs in `backend/.env`. Preserve `instance/food_calorie.db` when updating the source tree.

See [README.md](README.md) for API route details.
