"""Database schema setup shared by the FastAPI service and import tools."""
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path


from database.nutrition_data import FOODS

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack")
SOURCE_VERIFICATION_FILE = Path(__file__).with_name("usda_source_verification.json")
if SOURCE_VERIFICATION_FILE.exists():
    SOURCE_VERIFICATION = json.loads(SOURCE_VERIFICATION_FILE.read_text(encoding="utf-8"))
    VERIFIED_SR_LEGACY_IDS = {
        str(record["fdc_id"])
        for record in SOURCE_VERIFICATION.get("matched_existing_records", [])
    }
else:
    VERIFIED_SR_LEGACY_IDS = set()


# =============================================================== setup

def connect(db_path):
    """Open a connection with the settings this app relies on."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row              # rows can be read like dicts: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")    # SQLite switches foreign keys off by default
    return conn


def init_db(conn):
    """Create tables and add any built-in foods missing from an existing database.

    Existing rows, including user-created foods and logged food references, remain intact.
    Returns the number of built-in foods inserted.
    """
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

    # Keep existing databases usable while adding provenance fields. All new
    # columns have conservative defaults; old food and meal rows are preserved.
    existing_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(foods)").fetchall()
    }
    metadata_columns = {
        "source_name": "TEXT",
        "source_record_id": "TEXT",
        "preparation_state": "TEXT NOT NULL DEFAULT 'unspecified'",
        "reference_basis": "TEXT NOT NULL DEFAULT 'per 100 g'",
        "verification_status": "TEXT NOT NULL DEFAULT 'needs_review'",
        "nutrition_method": "TEXT NOT NULL DEFAULT 'source_recorded'",
        "record_type": "TEXT NOT NULL DEFAULT 'unspecified'",
        "cuisine_scope": "TEXT NOT NULL DEFAULT 'unclassified'",
    }
    for column, definition in metadata_columns.items():
        if column not in existing_columns:
            conn.execute(f"ALTER TABLE foods ADD COLUMN {column} {definition}")

    foods_with_metadata = [
        {**food, **_food_provenance(food)}
        for food in _builtin_foods()
    ]
    cursor = conn.executemany(
        """INSERT OR IGNORE INTO foods (name, category, serving_unit, serving_grams,
                              calories_per_100g, protein_per_100g, carbs_per_100g,
                              fat_per_100g, fiber_per_100g, ai_prompt, source,
                              source_name, source_record_id, preparation_state,
                              reference_basis, verification_status, nutrition_method,
                              record_type, cuisine_scope)
           VALUES (:name, :category, :serving_unit, :serving_grams,
                   :calories, :protein, :carbs, :fat, :fiber, :ai_prompt, :source,
                   :source_name, :source_record_id, :preparation_state,
                   :reference_basis, :verification_status, :nutrition_method,
                   :record_type, :cuisine_scope)""",
        foods_with_metadata,
    )

    for food in foods_with_metadata:
        conn.execute(
            """UPDATE foods SET source_name = ?, source_record_id = ?,
                      preparation_state = ?, reference_basis = ?,
                      verification_status = ?, nutrition_method = ?,
                      record_type = ?, cuisine_scope = ?
               WHERE name = ? AND is_custom = 0 AND (
                   verification_status = 'needs_review' OR source_name IS NULL
                   OR source_record_id IS NULL OR record_type = 'unspecified'
                   OR cuisine_scope = 'unclassified'
               )""",
            (
                food["source_name"], food["source_record_id"],
                food["preparation_state"], food["reference_basis"],
                food["verification_status"], food["nutrition_method"],
                food["record_type"], food["cuisine_scope"],
                food["name"],
            ),
        )
    conn.commit()
    return max(cursor.rowcount, 0)


def _builtin_foods():
    """Return curated and source-imported foods, when the import exists."""
    import json

    imported_path = Path(__file__).with_name("usda_foods.json")
    if not imported_path.exists():
        return FOODS
    imported = json.loads(imported_path.read_text(encoding="utf-8"))
    return [*FOODS, *imported]


def _food_provenance(food):
    """Normalize source labels already present in the built-in catalog.

    This records provenance without implying that the current values have
    been independently re-verified.
    """
    source = str(food.get("source") or "")
    source_name = food.get("source_name") or "Unspecified source"
    source_record_id = None
    preparation_state = food.get("preparation_state") or "unspecified"
    nutrition_method = food.get("nutrition_method") or "source_recorded"
    verification_status = food.get("verification_status") or "needs_review"

    if food.get("source_name"):
        source_name = food["source_name"]
        source_record_id = food.get("source_record_id")
    match = re.search(r"INDB\s+([A-Z]{2,5}\d{2,5})", source)
    if not food.get("source_name") and match:
        source_name = "Indian Nutrient Databank (INDB)"
        source_record_id = match.group(1)
        preparation_state = "prepared recipe"
        verification_status = "calculated"
        nutrition_method = "INDB recipe calculation from ingredient quantities and nutrient-retention factors; not independently reproduced"
    elif not food.get("source_name"):
        match = re.search(r"USDA\s+FNDDS\s+(\d+)", source)
        if match:
            source_name = "USDA FoodData Central — FNDDS"
            source_record_id = match.group(1)
            preparation_state = "as described by source record"
            verification_status = "incomplete"
            nutrition_method = "USDA source cited in catalog; this release was not rechecked"
        else:
            match = re.search(r"USDA\s+SR Legacy\s+(\d+)", source)
            if match:
                source_name = "USDA FoodData Central — SR Legacy"
                source_record_id = match.group(1)
                if source_record_id in VERIFIED_SR_LEGACY_IDS:
                    verification_status = "verified"
                    nutrition_method = "USDA-reported nutrient values matched to the official April 2018 SR Legacy file"
                else:
                    verification_status = "incomplete"
                    nutrition_method = "USDA source cited in catalog; source values not rechecked"
                if re.search(r"\braw\b", source, re.IGNORECASE):
                    preparation_state = "raw"
                elif re.search(r"\b(boiled|cooked|baked|roasted|fried)\b", source, re.IGNORECASE):
                    preparation_state = "as described by source record"
                else:
                    preparation_state = "not stated in catalog source label"
            elif source:
                source_name = source.split("(", 1)[0].strip()
                table_match = re.search(r"\b(Table\s+\d+)\b", source, re.IGNORECASE)
                if table_match:
                    source_record_id = table_match.group(1)
                preparation_state = "prepared recipe; details need review"
                verification_status = "incomplete"

    record_type = food.get("record_type") or _catalog_record_type(food)
    cuisine_scope = food.get("cuisine_scope") or _catalog_cuisine_scope(food, source_name)
    return {
        "source_name": source_name,
        "source_record_id": source_record_id,
        "preparation_state": food.get("preparation_state") or preparation_state,
        "reference_basis": food.get("reference_basis") or "per 100 g",
        "verification_status": verification_status,
        "nutrition_method": nutrition_method,
        "record_type": record_type,
        "cuisine_scope": cuisine_scope,
    }


def _catalog_record_type(food):
    category = str(food.get("category", "")).lower()
    name = str(food.get("name", "")).lower()
    raw_categories = {"fruit", "vegetable", "herbs"}
    if category in raw_categories and name not in {"fruit salad", "green salad"}:
        return "raw_ingredient"
    return "prepared_food"


def _catalog_cuisine_scope(food, source_name):
    name = str(food.get("name", "")).lower()
    source_name = str(source_name).lower()
    international_names = {"pizza", "burger", "french fries"}
    if "indian nutrient databank" in source_name or "sarkar" in source_name:
        return "indian"
    if name in international_names:
        return "international"
    if food.get("category") == "Fast Food":
        return "international"
    if food.get("category") in {"Fruit", "Vegetable", "Herbs", "Salad"}:
        return "shared_ingredient"
    return "indian"



def initialize_database(db_path):
    """Create/upgrade the SQLite schema and seed missing catalog rows."""
    conn = connect(db_path)
    try:
        return init_db(conn)
    finally:
        conn.close()
