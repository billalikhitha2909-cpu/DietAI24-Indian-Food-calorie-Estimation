"""Build the USDA SR Legacy portion of the local food catalog.

The script imports only source records with all five nutrients required by the
current SQLite schema. It does not estimate or synthesize nutrition values.
Run from the project root after obtaining the official SR Legacy CSV archive.
"""

import ast
import csv
import io
import json
import re
import zipfile
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "datasets" / "FoodData_Central_sr_legacy_food_csv_2018-04.zip"
OUTPUT = ROOT / "database" / "usda_foods.json"
VERIFICATION_OUTPUT = ROOT / "database" / "usda_source_verification.json"
BASE = "FoodData_Central_sr_legacy_food_csv_2018-04/"
NEEDED_NUTRIENTS = {"1008", "1003", "1004", "1005", "1079"}
NUTRIENT_FIELDS = {
    "1008": "calories",
    "1003": "protein",
    "1004": "fat",
    "1005": "carbs",
    "1079": "fiber",
}

RAW_CATEGORIES = {
    "Vegetables and Vegetable Products",
    "Fruits and Fruit Juices",
    "Nut and Seed Products",
    "Spices and Herbs",
    "Legumes and Legume Products",
    "Cereal Grains and Pasta",
    "Dairy and Egg Products",
    "Beef Products",
    "Poultry Products",
    "Pork Products",
    "Lamb, Veal, and Game Products",
    "Finfish and Shellfish Products",
    "Fresh Water Fish and Shellfish",
}
PREPARED_CATEGORIES = {
    "Baked Products",
    "Sweets",
    "Soups, Sauces, and Gravies",
    "Meals, Entrees, and Side Dishes",
    "Snacks",
    "Restaurant Foods",
    "Fast Foods",
}
PREPARATION_WORDS = {
    "cooked", "boiled", "fried", "roasted", "baked", "broiled", "grilled",
    "steamed", "stewed", "toasted", "smoked", "pickled", "canned", "dried",
    "unprepared", "uncooked", "raw", "ready-to-eat", "prepared-from-recipe",
}
STATE_NOISE = {
    "raw", "fresh", "unprepared", "uncooked", "cooked", "boiled", "fried",
    "roasted", "baked", "broiled", "grilled", "steamed", "stewed", "toasted",
    "smoked", "canned", "pickled", "with", "without", "salt", "added", "drained",
    "solids", "liquids", "and", "or", "the", "as", "to", "from", "recipe",
    "commercially", "prepared", "ready", "heat", "thawed", "frozen", "edible",
    "portion", "includes", "foods", "for", "usda", "food", "distribution", "program",
    "mature", "seeds", "separable", "lean", "fat", "only", "skin", "removed",
}
INDIAN_TERMS = re.compile(
    r"\b(bengal gram|besan|mung|mungo|pigeon pea|curry leaf|curry powder|"
    r"turmeric|tamarind|chapati|roti|naan|dosa|samosa|papad|ghee|fenugreek|"
    r"cardamom|coriander|cumin|millet|sorghum|okra|chickpea)\b",
    re.IGNORECASE,
)
BRAND_TERMS = re.compile(
    r"\b(PILLSBURY|GOYA|NESTLE|KELLOGG|PEPPERIDGE|BETTY CROCKER|"
    r"MCDONALD|BURGER KING|WENDY'S|TACO BELL|APPLEBEE|CHOBANI|"
    r"DANNON|YOPLAIT|KRAFT|HEINZ|CAMPBELL|SMART SOUP|NATURE VALLEY|"
    r"QUAKER|FROSTED FLAKES|CHEERIOS|OREO|TWIZZLERS|ALMOND JOY)\b",
    re.IGNORECASE,
)


def read_csv(zf, name):
    return list(csv.DictReader(io.TextIOWrapper(zf.open(BASE + name), encoding="utf-8-sig")))


def singular(token):
    aliases = {"mungo": "mung", "chickpeas": "chickpea", "bananas": "banana"}
    if token in aliases:
        return aliases[token]
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def core_key(name):
    tokens = [singular(t) for t in re.findall(r"[a-z0-9]+", name.lower())]
    kept = [t for t in tokens if t not in STATE_NOISE]
    return " ".join(kept)


def preparation_state(description):
    text = description.lower()
    if re.search(r"\b(raw|uncooked)\b", text):
        return "raw"
    if "unprepared" in text:
        return "unprepared"
    methods = ["boiled", "fried", "roasted", "baked", "broiled", "grilled", "steamed", "stewed", "toasted", "smoked", "pickled", "canned", "dried"]
    for method in methods:
        if re.search(rf"\b{method}\b", text):
            return method
    if "prepared-from-recipe" in text or "prepared from recipe" in text:
        return "prepared from recipe"
    if "cooked" in text:
        return "cooked"
    return "not stated in source description"


def record_type(description, category):
    if category == "American Indian/Alaska Native Foods":
        return None
    if category in RAW_CATEGORIES:
        if re.search(r"\b(cooked|fried|roasted|baked|broiled|grilled|steamed|stewed|toasted|smoked|pickled)\b", description, re.I):
            return "prepared_food"
        return "raw_ingredient"
    if category in PREPARED_CATEGORIES:
        return "prepared_food"
    if re.search(r"\b(cooked|fried|roasted|baked|broiled|grilled|steamed|stewed|ready-to-eat|prepared-from-recipe)\b", description, re.I):
        return "prepared_food"
    return None


def classify_cuisine(description):
    return "indian" if INDIAN_TERMS.search(description) else "international"


def existing_catalog():
    module = ast.parse((ROOT / "database" / "nutrition_data.py").read_text(encoding="utf-8"))
    for node in module.body:
        if isinstance(node, ast.Assign) and any(getattr(target, "id", None) == "FOODS" for target in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError("FOODS list was not found in nutrition_data.py")


def allowed_candidate(food, category, existing_keys, existing_names):
    name = food["description"].strip()
    if not name or not food["food_category_id"]:
        return False
    if BRAND_TERMS.search(name):
        return False
    if name.startswith("American Indian/") or category == "American Indian/Alaska Native Foods":
        return False
    if re.search(r"\b(brand|brand name|babyfood|infant formula)\b", name, re.I):
        return False

    key = core_key(name)
    if not key or key in existing_keys:
        return False
    # Guard against a source spelling that differs only slightly from an existing
    # display name after preparation words have been removed.
    for prior in existing_names:
        prior_key = core_key(prior)
        if prior_key and SequenceMatcher(None, key, prior_key).ratio() >= 0.94:
            return False
    return True


def build():
    if not ARCHIVE.exists():
        raise FileNotFoundError(f"Download the official USDA archive first: {ARCHIVE}")

    known = existing_catalog()
    existing_keys = {core_key(food["name"]) for food in known}
    existing_names = [food["name"] for food in known]

    with zipfile.ZipFile(ARCHIVE) as zf:
        foods = read_csv(zf, "food.csv")
        categories = {row["id"]: row["description"] for row in read_csv(zf, "food_category.csv")}
        portions = defaultdict(list)
        for row in read_csv(zf, "food_portion.csv"):
            try:
                grams = float(row["gram_weight"])
            except (TypeError, ValueError):
                continue
            if 1 <= grams <= 3000:
                portions[row["fdc_id"]].append((int(row["seq_num"] or 999), grams, row))

        nutrients = defaultdict(dict)
        for row in read_csv(zf, "food_nutrient.csv"):
            if row["nutrient_id"] not in NEEDED_NUTRIENTS or not row["amount"]:
                continue
            try:
                amount = float(row["amount"])
            except ValueError:
                continue
            nutrients[row["fdc_id"]][row["nutrient_id"]] = amount

    verified_existing = []
    mismatches = []
    for food in known:
        match = re.search(r"USDA SR Legacy\s+(\d+)", str(food.get("source", "")))
        if not match:
            continue
        fid = match.group(1)
        source_values = nutrients.get(fid, {})
        catalog_values = {
            "1008": float(food["calories"]),
            "1003": float(food["protein"]),
            "1004": float(food["fat"]),
            "1005": float(food["carbs"]),
            "1079": float(food["fiber"]),
        }
        differences = {
            nutrient_id: {"catalog": catalog_values[nutrient_id], "usda": source_values.get(nutrient_id)}
            for nutrient_id in NEEDED_NUTRIENTS
            if nutrient_id not in source_values or abs(source_values[nutrient_id] - catalog_values[nutrient_id]) > 0.051
        }
        if differences:
            mismatches.append({"fdc_id": fid, "name": food["name"], "differences": differences})
        else:
            verified_existing.append({"fdc_id": fid, "name": food["name"], "nutrient_ids": sorted(NEEDED_NUTRIENTS)})
    if mismatches:
        raise RuntimeError(f"Existing USDA SR Legacy values did not match the official file: {mismatches}")
    VERIFICATION_OUTPUT.write_text(json.dumps({
        "dataset": "USDA FoodData Central SR Legacy",
        "release": "April 2018",
        "method": "Compare the five per-100-g core values by FDC ID; accept differences up to 0.051 for catalog rounding.",
        "matched_existing_records": verified_existing,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    raw_candidates = []
    prepared_candidates = []
    used_keys = set(existing_keys)
    candidates = []
    for food in foods:
        fid = food["fdc_id"]
        values = nutrients[fid]
        if not NEEDED_NUTRIENTS.issubset(values):
            continue
        if any(value < 0 for value in values.values()):
            continue
        if values["1008"] > 900 or any(values[k] > 100 for k in {"1003", "1004", "1005", "1079"}):
            continue
        category = categories.get(food["food_category_id"], "Uncategorized")
        kind = record_type(food["description"], category)
        if kind is None or not allowed_candidate(food, category, used_keys, existing_names):
            continue
        key = (core_key(food["description"]), preparation_state(food["description"]))
        candidates.append((food, category, values, kind, key))

    # Collapse source synonyms and duplicate label rows while retaining genuinely
    # different food preparation states (for example raw versus cooked).
    indian_raw = []
    other_raw = []
    for item in candidates:
        food, category, _values, kind, key = item
        if kind != "raw_ingredient":
            continue
        (indian_raw if classify_cuisine(food["description"]) == "indian" else other_raw).append(item)

    category_priority = {
        "Spices and Herbs": 0,
        "Legumes and Legume Products": 1,
        "Cereal Grains and Pasta": 2,
        "Vegetables and Vegetable Products": 3,
        "Fruits and Fruit Juices": 4,
        "Nut and Seed Products": 5,
        "Dairy and Egg Products": 6,
        "Finfish and Shellfish Products": 7,
        "Fresh Water Fish and Shellfish": 8,
        "Poultry Products": 9,
        "Beef Products": 10,
        "Lamb, Veal, and Game Products": 11,
        "Pork Products": 12,
    }

    def sort_key(item):
        food, category, _values, _kind, _key = item
        return (category_priority.get(category, 99), int(food["fdc_id"]), food["description"].casefold())

    raw_target = 250
    prepared_target = 168
    selected = []
    seen = set()

    def take(items, target, kind, category_filter=None):
        added = 0
        if target <= 0:
            return 0
        for item in sorted(items, key=sort_key):
            food, item_category, values, item_kind, key = item
            if category_filter is not None and item_category != category_filter:
                continue
            if item_kind != kind or key in seen:
                continue
            seen.add(key)
            selected.append(item)
            added += 1
            if added == target:
                return added
        return added

    raw_added = take(indian_raw, 60, "raw_ingredient")
    raw_category_targets = {
        "Spices and Herbs": 25,
        "Legumes and Legume Products": 35,
        "Cereal Grains and Pasta": 20,
        "Vegetables and Vegetable Products": 35,
        "Fruits and Fruit Juices": 30,
        "Nut and Seed Products": 25,
        "Dairy and Egg Products": 20,
        "Finfish and Shellfish Products": 20,
        "Fresh Water Fish and Shellfish": 5,
        "Poultry Products": 15,
        "Beef Products": 10,
        "Lamb, Veal, and Game Products": 5,
        "Pork Products": 5,
    }
    for category, target in raw_category_targets.items():
        already_selected = sum(
            1 for item in selected
            if item[1] == category and item[3] == "raw_ingredient"
        )
        raw_added += take(other_raw, target - already_selected, "raw_ingredient", category)
    raw_selected = sum(1 for item in selected if item[3] == "raw_ingredient")
    raw_added += take(other_raw, raw_target - raw_selected, "raw_ingredient")

    prep_categories = [
        "Meals, Entrees, and Side Dishes",
        "Soups, Sauces, and Gravies",
        "Vegetables and Vegetable Products",
        "Legumes and Legume Products",
        "Cereal Grains and Pasta",
        "Dairy and Egg Products",
        "Finfish and Shellfish Products",
        "Poultry Products",
        "Baked Products",
        "Sweets",
        "Fast Foods",
        "Restaurant Foods",
        "Snacks",
    ]
    prep_order = {name: ix for ix, name in enumerate(prep_categories)}
    prepared_items = [item for item in candidates if item[3] == "prepared_food"]
    prepared_items.sort(key=lambda item: (prep_order.get(item[1], 99), sort_key(item)))
    prepared_targets = {
        "Meals, Entrees, and Side Dishes": 15,
        "Soups, Sauces, and Gravies": 14,
        "Vegetables and Vegetable Products": 15,
        "Legumes and Legume Products": 14,
        "Cereal Grains and Pasta": 10,
        "Dairy and Egg Products": 8,
        "Finfish and Shellfish Products": 10,
        "Fresh Water Fish and Shellfish": 3,
        "Poultry Products": 8,
        "Beef Products": 4,
        "Lamb, Veal, and Game Products": 3,
        "Pork Products": 3,
        "Baked Products": 14,
        "Sweets": 12,
        "Fast Foods": 8,
        "Restaurant Foods": 3,
        "Snacks": 10,
    }
    prepared_added = 0
    for category, target in prepared_targets.items():
        prepared_added += take(prepared_items, target, "prepared_food", category)
    prepared_added += take(prepared_items, prepared_target - prepared_added, "prepared_food")

    if raw_added != raw_target or prepared_added != prepared_target:
        raise RuntimeError(
            f"Only found {raw_added} raw ingredients and {prepared_added} prepared foods; "
            f"required {raw_target} and {prepared_target}. No placeholders were written."
        )

    records = []
    for food, category, values, kind, _key in selected:
        fid = food["fdc_id"]
        portions_for_food = sorted(portions.get(fid, []), key=lambda value: value[0])
        if portions_for_food:
            _seq, serving_grams, portion = portions_for_food[0]
            serving_unit = (portion.get("portion_description") or portion.get("modifier") or "serving").strip()
        else:
            serving_grams = 100.0
            serving_unit = "100 g"
        description = food["description"].strip()
        state = preparation_state(description)
        records.append({
            "name": description,
            "category": category,
            "serving_unit": serving_unit,
            "serving_grams": serving_grams,
            "calories": values["1008"],
            "protein": values["1003"],
            "fat": values["1004"],
            "carbs": values["1005"],
            "fiber": values["1079"],
            "ai_prompt": f"a photo of {description}",
            "source": f"USDA SR Legacy {fid} ({description}); April 2018 release",
            "source_name": "USDA FoodData Central — SR Legacy (April 2018)",
            "source_record_id": str(fid),
            "preparation_state": state,
            "reference_basis": "per 100 g as reported by USDA SR Legacy",
            "verification_status": "verified",
            "nutrition_method": "USDA-reported nutrient values; source record imported directly",
            "record_type": kind,
            "cuisine_scope": classify_cuisine(description),
        })

    if len(records) != raw_target + prepared_target:
        raise AssertionError("Importer failed to produce the required distinct record count")
    OUTPUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} USDA records to {OUTPUT}")
    print(f"Raw ingredients: {raw_added}; prepared foods: {prepared_added}")
    print(f"Indian tagged: {sum(r['cuisine_scope'] == 'indian' for r in records)}")


if __name__ == "__main__":
    build()
