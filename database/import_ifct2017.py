"""Import traceable IFCT 2017 records into the local demo database.

The original IFCT rows are retained in food_source_records. Only records with
all calculator-required nutrients enter foods; incomplete values are never
filled with zero. Existing food nutrients are never overwritten.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "instance" / "food_calorie.db"
INPUT = Path(__file__).with_name("ifct2017_foods.json")
SOURCE = "Indian Food Composition Tables 2017 (IFCT 2017)"

SOURCE_TABLE = """
CREATE TABLE IF NOT EXISTS food_source_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    food_id INTEGER REFERENCES foods(id) ON DELETE SET NULL,
    source_name TEXT NOT NULL,
    publisher TEXT,
    source_record_id TEXT NOT NULL,
    source_food_name TEXT NOT NULL,
    scientific_name TEXT,
    category TEXT,
    preparation_state TEXT NOT NULL,
    reference_basis TEXT NOT NULL,
    source_units_json TEXT NOT NULL,
    nutrients_json TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    nutrition_method TEXT NOT NULL,
    source_url TEXT,
    imported_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (source_name, source_record_id)
)
"""


def normalize(name: str) -> str:
    name = re.sub(r"\([^)]*\)", " ", name.lower())
    return re.sub(r"[^a-z0-9]+", " ", name).strip()


def valid_source_records(records: list[dict]) -> None:
    codes = [str(row.get("source_record_id", "")) for row in records]
    if len(records) != 528 or len(set(codes)) != 528:
        raise ValueError(f"Expected 528 unique IFCT records, received {len(records)}")
    for row in records:
        if row.get("source_name") != SOURCE or row.get("reference_basis") != "per 100 g edible portion":
            raise ValueError(f"Invalid source or reference basis for {row.get('source_record_id')}")
        nutrients = row.get("nutrients") or {}
        for key in ("energy_kcal", "protein_g", "carbohydrate_g", "fat_g", "fiber_g"):
            value = nutrients.get(key)
            if value is not None and (not isinstance(value, (int, float)) or value < 0):
                raise ValueError(f"Invalid {key} for {row.get('source_record_id')}")


def import_records(db_path: Path = DB, input_path: Path = INPUT) -> dict:
    records = json.loads(input_path.read_text(encoding="utf-8"))
    valid_source_records(records)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(SOURCE_TABLE)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_food_source_records_food ON food_source_records(food_id)")

        # Refresh labels for catalog rows previously created by this importer
        # if the PDF line extraction was corrected. Never rename a pre-existing
        # USDA/INDB/user catalog row.
        for row in records:
            source_record = conn.execute(
                "SELECT food_id FROM food_source_records WHERE source_name=? AND source_record_id=?",
                (SOURCE, row["source_record_id"]),
            ).fetchone()
            if source_record and source_record["food_id"]:
                linked = conn.execute(
                    "SELECT source_name,source_record_id FROM foods WHERE id=?",
                    (source_record["food_id"],),
                ).fetchone()
                if linked and linked["source_name"] == SOURCE and linked["source_record_id"] == row["source_record_id"]:
                    collision = conn.execute(
                        "SELECT id FROM foods WHERE name=? COLLATE NOCASE AND id<>?",
                        (row["name"], source_record["food_id"]),
                    ).fetchone()
                    if not collision:
                        conn.execute(
                            "UPDATE foods SET name=?, category=?, ai_prompt=?, preparation_state=?, record_type=? WHERE id=?",
                            (row["name"], row["category"],
                             f"{row['name']}, {row['preparation_state']} Indian food",
                             row["preparation_state"],
                             "prepared_food" if row["preparation_state"] not in {"raw", "unspecified"} else "raw_ingredient",
                             source_record["food_id"]),
                        )

        before_foods = conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
        before_source = conn.execute("SELECT COUNT(*) FROM food_source_records WHERE source_name=?", (SOURCE,)).fetchone()[0]
        existing = {normalize(row["name"]): row["id"] for row in conn.execute("SELECT id,name FROM foods")}
        inserted = 0
        matched = 0
        incomplete = 0
        duplicate_catalog_names = 0

        for row in records:
            nutrients = row["nutrients"]
            complete = row["verification_status"] == "verified" and all(
                nutrients.get(k) is not None for k in
                ("energy_kcal", "protein_g", "carbohydrate_g", "fat_g", "fiber_g")
            )
            key = normalize(row["name"])
            food_id = existing.get(key)
            if food_id is not None:
                matched += 1
            elif not complete:
                incomplete += 1
            else:
                # A same-name collision within the incoming source should be
                # linked to the first record, never duplicated or renamed.
                if key in existing:
                    food_id = existing[key]
                    matched += 1
                else:
                    state = row["preparation_state"]
                    name = row["name"]
                    record_type = "prepared_food" if state not in {"raw", "unspecified"} else "raw_ingredient"
                    cursor = conn.execute(
                        """INSERT OR IGNORE INTO foods
                        (name, category, serving_unit, serving_grams, calories_per_100g,
                         protein_per_100g, carbs_per_100g, fat_per_100g, fiber_per_100g,
                         ai_prompt, source, source_name, source_record_id, preparation_state,
                         reference_basis, verification_status, nutrition_method, record_type, cuisine_scope)
                        VALUES (?, ?, '100 g', 100, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'verified', ?, ?, 'indian')""",
                        (name, row["category"], nutrients["energy_kcal"], nutrients["protein_g"],
                         nutrients["carbohydrate_g"], nutrients["fat_g"], nutrients["fiber_g"],
                         f"{name}, {state} Indian food", f"IFCT 2017 {row['source_record_id']}",
                         SOURCE, row["source_record_id"], state, row["reference_basis"],
                         row["nutrition_method"], record_type),
                    )
                    food_id = cursor.lastrowid or conn.execute(
                        "SELECT id FROM foods WHERE name=? COLLATE NOCASE", (name,)
                    ).fetchone()[0]
                    if cursor.rowcount:
                        inserted += 1
                    else:
                        duplicate_catalog_names += 1
                    existing[key] = food_id

            conn.execute(
                """INSERT INTO food_source_records
                (food_id, source_name, publisher, source_record_id, source_food_name,
                 scientific_name, category, preparation_state, reference_basis,
                 source_units_json, nutrients_json, verification_status,
                 nutrition_method, source_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_name, source_record_id) DO UPDATE SET
                    food_id=excluded.food_id, publisher=excluded.publisher,
                    source_food_name=excluded.source_food_name,
                    scientific_name=excluded.scientific_name, category=excluded.category,
                    preparation_state=excluded.preparation_state,
                    reference_basis=excluded.reference_basis,
                    source_units_json=excluded.source_units_json,
                    nutrients_json=excluded.nutrients_json,
                    verification_status=excluded.verification_status,
                    nutrition_method=excluded.nutrition_method, source_url=excluded.source_url""",
                (food_id, row["source_name"], row["publisher"], row["source_record_id"],
                 row["source_food_name"], row["scientific_name"], row["category"],
                 row["preparation_state"], row["reference_basis"],
                 json.dumps(row["source_units"], ensure_ascii=False, sort_keys=True),
                 json.dumps(nutrients, ensure_ascii=False, sort_keys=True),
                 row["verification_status"], row["nutrition_method"], row["source_url"]),
            )

        conn.commit()
        after_foods = conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
        source_total = conn.execute("SELECT COUNT(*) FROM food_source_records WHERE source_name=?", (SOURCE,)).fetchone()[0]
        return {
            "foods_before": before_foods,
            "foods_after": after_foods,
            "new_foods": after_foods - before_foods,
            "ifct_source_records_before": before_source,
            "ifct_source_records_after": source_total,
            "ifct_source_rows_added": source_total - before_source,
            "matched_existing_foods": matched,
            "incomplete_not_added_to_catalog": incomplete,
            "duplicate_catalog_name_collisions": duplicate_catalog_names,
            "foreign_key_errors": len(conn.execute("PRAGMA foreign_key_check").fetchall()),
            "integrity_check": conn.execute("PRAGMA integrity_check").fetchone()[0],
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    print(json.dumps(import_records(), indent=2))
