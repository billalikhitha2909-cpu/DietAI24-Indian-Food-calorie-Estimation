import logging
from backend.app.database.connection import get_connection
import threading


from backend.app.core import config


logger = logging.getLogger(__name__)


def load_classifier(app):
    """Load CLIP once in a background thread."""

    try:
        import torch

        from services.food_classifier import FoodClassifier

        torch.set_num_threads(2)

        classifier = FoodClassifier(
            config.MODEL_NAME,
            config.MODEL_CACHE_DIR,
            config.HIGH_CONFIDENCE,
            config.LOW_CONFIDENCE,
            config.FOOD_GATE_THRESHOLD,
            config.SUGGESTION_MIN_CONFIDENCE,
            config.MAX_SUGGESTIONS,
        )

        classifier.model.to("cpu")

        conn = get_connection()

        try:
            foods = [
                dict(row)
                for row in conn.execute(
                    "SELECT id, name, ai_prompt FROM foods ORDER BY name"
                ).fetchall()
            ]
        finally:
            conn.close()

        classifier.set_foods(foods)

        app.state.classifier = classifier
        app.state.classifier_error = None

        logger.info(
            "CLIP model ready with %d foods on CPU",
            len(classifier.foods),
        )

    except Exception:
        logger.exception("Could not load the CLIP model")

        app.state.classifier_error = (
            "The AI model could not be loaded. Check the server log."
        )


def start_classifier_loading(app):
    """Start model loading without blocking API startup."""

    app.state.classifier = None
    app.state.classifier_error = None

    thread = threading.Thread(
        target=load_classifier,
        args=(app,),
        name="load-clip",
        daemon=True,
    )

    thread.start()

    app.state.classifier_thread = thread
