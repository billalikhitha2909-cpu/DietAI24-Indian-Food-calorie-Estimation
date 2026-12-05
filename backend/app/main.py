from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.services.classifier_manager import start_classifier_loading
from backend.app.core import config
from backend.app.routes.predict import router as predict_router
from backend.app.routes.food_log_manage import router as food_log_manage_router
from backend.app.routes.history import router as history_router
from backend.app.routes.dashboard import router as dashboard_router
from backend.app.routes.calculation import router as calculation_router
from backend.app.routes.user import router as user_router
from backend.app.routes.foods import router as foods_router
from backend.app.routes.food_logs import router as food_logs_router
from backend.app.routes.auth import router as auth_router
from database.setup import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database(config.DATABASE_PATH)
    if config.LOAD_CLIP:
        start_classifier_loading(app)
    else:
        app.state.classifier = None
        app.state.classifier_error = None
        app.state.classifier_disabled = True
    yield


app = FastAPI(
    title="AI Food Calorie Counter API",
    description="Food recognition and calorie tracking API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(foods_router)
app.include_router(calculation_router)
app.include_router(food_logs_router)
app.include_router(food_log_manage_router)
app.include_router(history_router)
app.include_router(dashboard_router)
app.include_router(user_router)
app.include_router(predict_router)


@app.get("/")
def root():
    return {
        "success": True,
        "message": "AI Food Calorie Counter API is running"
    }


@app.get("/api/status")
def status():
    if getattr(app.state, "classifier_disabled", False):
        return {
            "success": True,
            "status": "disabled",
            "classifier_ready": False,
            "message": "Local CLIP is disabled; Gemini recognition is available",
        }
    classifier = getattr(app.state, "classifier", None)
    classifier_error = getattr(app.state, "classifier_error", None)

    if classifier is not None:
        return {
            "success": True,
            "status": "ready",
            "classifier_ready": True,
            "message": "AI food recognition model is ready"
        }

    if classifier_error:
        return {
            "success": False,
            "status": "error",
            "classifier_ready": False,
            "message": classifier_error
        }

    return {
        "success": True,
        "status": "loading",
        "classifier_ready": False,
        "message": "AI food recognition model is loading"
    }
