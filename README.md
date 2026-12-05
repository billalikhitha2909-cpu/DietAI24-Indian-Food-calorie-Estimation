# Calorie Counter

React application for meal photo recognition, portion review, nutrition calculation from SQLite, and meal history. This is an educational demonstration; food identity and image-based portion estimates can be uncertain.

## Architecture

```mermaid
flowchart LR
    User --> Web[React + Vite]
    Web -->|JSON / multipart, HTTP-only JWT cookie| API[FastAPI + Uvicorn :8081]
    API --> Auth[JWT authentication]
    API --> Gemini[Gemini recognition]
    API --> CLIP[Optional local CLIP]
    API --> Calc[Portion and nutrition calculator]
    API --> Repo[SQLite repository]
    Repo --> DB[(instance/food_calorie.db)]
    Gemini --> Provider[Google Gemini API]
```

FastAPI is the only backend web server. Nutrition values are read and calculated from SQLite. Gemini identifies foods and estimates portions; it does not provide nutrient values.

## Stack

- Frontend: React, React Router, Vite, CSS, Lucide
- Backend: Python, FastAPI, Uvicorn, Pydantic, JWT cookies
- Storage: SQLite
- Recognition: Gemini multi-food recognition and optional local CLIP
- Image processing: Pillow

## Run locally

Install Python dependencies from the project root:

```powershell
.venv\Scripts\pip.exe install -r requirements.txt
```

Start FastAPI:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081 --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

## Docker and Render deployment

Run the FastAPI container and keep its SQLite file in the local `instance/` directory:

```powershell
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
# Add GEMINI_API_KEY to backend/.env only if it is not already there, then:
docker compose up --build
```

The API runs at `http://localhost:8081`. For Render, use the root `render.yaml` Blueprint to deploy the Dockerized API and React static site. Follow [DEPLOYMENT.md](DEPLOYMENT.md) for Blueprint setup, secrets, and SQLite persistence details.

The default Render Blueprint is configured for a demo. Render's free service filesystem is ephemeral; use a paid persistent disk or migrate to a managed database to retain accounts and meal logs across restarts.

Open the Vite URL shown in the terminal. The frontend API client uses `http://localhost:8081/api`. Put `GEMINI_API_KEY` in `backend/.env` to enable Gemini. FastAPI startup initializes the SQLite schema and loads missing catalog rows without replacing existing data.

## API routes

| Area | Routes |
|---|---|
| Authentication | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` |
| Recognition | `POST /api/food/analyze` (Gemini), `POST /api/predict` (CLIP) |
| Catalog and nutrition | `GET /api/foods`, `POST /api/calculate`, `POST /api/calculate/batch` |
| Meal logs | `POST /api/food-log`, `POST /api/food-log/batch`, `PUT` and `DELETE /api/food-log/<id>` |
| Summary | `GET /api/dashboard`, `GET /api/history` |
| Profile | `PUT /api/user/profile`, `PUT /api/user/goal` |

## Key files

- `backend/app/main.py` — FastAPI app, CORS, startup and route registration
- `backend/app/routes/` — auth, food recognition, catalog, nutrition, history, and profile routes
- `backend/app/database/` — SQLite connection and repository
- `backend/app/services/` — authentication, Gemini recognition, CLIP lifecycle
- `backend/app/core/config.py` — environment, database, upload, and model settings
- `database/setup.py` — idempotent schema migration and catalog initialization
- `services/calorie_calculator.py` — portion and nutrient calculations
- `frontend/src/` — React app and HTTP client

Keep `instance/food_calorie.db` to retain accounts, foods, and meal history.
