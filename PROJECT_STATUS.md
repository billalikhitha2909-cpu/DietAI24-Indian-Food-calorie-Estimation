# Current Project Status

The application uses a React/Vite frontend and a FastAPI backend. FastAPI serves the API on port 8081, stores users and meal logs in SQLite, and provides Gemini multi-food recognition plus optional local CLIP classification.

## Run

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081 --reload
```

```powershell
cd frontend
npm run dev
```

The frontend API base is `http://localhost:8081/api`. Set `GEMINI_API_KEY` in `backend/.env` for Gemini recognition. Keep `instance/food_calorie.db` to preserve accounts, foods, and meal history.

See [README.md](README.md) and [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) for current architecture and setup.
