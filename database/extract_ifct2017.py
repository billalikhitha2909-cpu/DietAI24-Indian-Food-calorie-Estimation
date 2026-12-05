"""Extract the IFCT 2017 proximate-composition food records from the local PDF.

This project copy is for the user's local demonstration. Do not redistribute
the extracted data without the written permission stated on IFCT 2017 p. iii.
The source table reports means per 100 g edible portion; energy is in kJ.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf


ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "datasets" / "IFCT2017.pdf"
OUTPUT = Path(__file__).with_name("ifct2017_foods.json")
SOURCE_URL = "https://www.nin.res.in/ebooks/IFCT2017_16122024.pdf"

CATEGORY_BY_CODE = {
    "A": "Cereals and millets",
    "B": "Grain legumes",
    "C": "Green leafy vegetables",
    "D": "Other vegetables",
    "E": "Fruits",
    "F": "Roots and tubers",
    "G": "Spices and condiments",
    "H": "Nuts and oil seeds",
    "I": "Sugars",
    "J": "Mushrooms",
    "K": "Miscellaneous foods",
    "L": "Milk and milk products",
    "M": "Eggs",
    "N": "Poultry",
    "O": "Animal meat",
    "P": "Marine fish",
    "Q": "Marine shellfish",
    "R": "Marine mollusks",
    "S": "Freshwater fish and shellfish",
}

CODE_RE = re.compile(r"^[A-S]\d{3}$")
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
SCIENTIFIC_RE = re.compile(r"\s*\(([A-Z][a-zA-Z-]+\s+[a-z][a-zA-Z-]+(?:\s+[^()]*)?)\)\s*$")


def mean_value(text: str | None) -> float | None:
    """Read the first (mean) value, without treating blank/NA as zero."""
    if not text or text.strip().upper() in {"NA", "N/A", "-", "—"}:
        return None
    match = NUMBER_RE.search(text.replace(",", ""))
    return float(match.group()) if match else None


def source_name(words, code_y, next_code_y, name_x, region_x):
    selected = [w for w in words if name_x <= w[0] < region_x
                # Food names can start slightly above their code and wrap to
                # the next line. Stop before the next row's wrapped label.
                and code_y - 7 <= w[1] < next_code_y - 7]
    lines: list[list] = []
    for word in sorted(selected, key=lambda item: (item[1], item[0])):
        # PDF boxes on one visual baseline can differ by a fraction of a
        # point. Cluster nearby baselines, then restore left-to-right order.
        if not lines or abs(word[1] - lines[-1][0][1]) > 1.2:
            lines.append([word])
        else:
            lines[-1].append(word)
    return " ".join(
        " ".join(w[4] for w in sorted(line, key=lambda item: item[0]))
        for line in lines
    ).strip()


def parse_record(words, code_word, next_code_y, layout):
    x_code, code_y, code = code_word[0], code_word[1], code_word[4]
    row_words = [w for w in words if abs(w[1] - code_y) <= 1.5]
    if layout == "proximate":
        name_x, region_x = 78, 270
        columns = {
            "regions": (265, 305), "moisture_g": (305, 367),
            "protein_g": (367, 428), "ash_g": (428, 480),
            "fat_g": (480, 540), "fiber_g": (540, 598),
            "carbohydrate_g": (705, 765), "energy_kj": (765, 830),
        }
    elif layout == "meat":
        name_x, region_x = 120, 292
        columns = {
            "regions": (292, 335), "moisture_g": (335, 418),
            "protein_g": (418, 510), "ash_g": (510, 590),
            "fat_g": (590, 685), "energy_kj": (685, 760),
        }
    else:
        name_x, region_x = 110, 320
        columns = {
            "regions": (320, 376), "moisture_g": (376, 456),
            "protein_g": (456, 536), "ash_g": (536, 616),
            "fat_g": (616, 696), "energy_kj": (696, 780),
        }

    name = source_name(words, code_y, next_code_y, name_x, region_x)
    if not name:
        raise ValueError(f"No IFCT food name extracted for {code}")
    scientific_match = SCIENTIFIC_RE.search(name)
    scientific_name = scientific_match.group(1).strip() if scientific_match else None
    display_name = SCIENTIFIC_RE.sub("", name).strip().rstrip(",; ")

    nutrients = {}
    for field, (xmin, xmax) in columns.items():
        candidates = [w for w in row_words if xmin <= w[0] < xmax]
        nutrients[field] = mean_value(" ".join(w[4] for w in candidates))

    energy_kj = nutrients.get("energy_kj")
    nutrients["energy_kcal"] = round(energy_kj / 4.184, 2) if energy_kj is not None else None
    category = CATEGORY_BY_CODE[code[0]]
    preparation_state = "raw"
    if code.startswith("M"):
        lowered = display_name.lower()
        preparation_state = "boiled" if "boiled" in lowered else ("omelet" if "omlet" in lowered or "omelet" in lowered else "raw")

    return {
        "source_name": "Indian Food Composition Tables 2017 (IFCT 2017)",
        "publisher": "ICMR - National Institute of Nutrition",
        "source_record_id": code,
        "source_food_name": name,
        "name": display_name,
        "scientific_name": scientific_name,
        "category": category,
        "preparation_state": preparation_state,
        "reference_basis": "per 100 g edible portion",
        "source_units": {"energy": "kJ per 100 g", "macros": "g per 100 g"},
        "nutrients": nutrients,
        "verification_status": "verified" if all(nutrients.get(k) is not None for k in
            ("energy_kcal", "protein_g", "carbohydrate_g", "fat_g", "fiber_g")) else "incomplete",
        "nutrition_method": "source_recorded; energy kJ converted to kcal by dividing by 4.184",
        "source_url": SOURCE_URL,
    }


def extract_records():
    if not PDF.exists():
        raise FileNotFoundError(f"Place the authentic IFCT 2017 PDF at {PDF}")
    document = pymupdf.open(PDF)
    records = []
    for page_index in range(40, 68):
        words = document[page_index].get_text("words")
        code_words = [w for w in words if CODE_RE.fullmatch(w[4]) and w[0] < 130]
        code_words.sort(key=lambda w: (w[1], w[0]))
        for index, word in enumerate(code_words):
            if index + 1 < len(code_words):
                next_y = code_words[index + 1][1]
            else:
                next_y = max(w[1] for w in words) + 10
            if page_index <= 56:
                layout = "proximate"
            elif page_index <= 61:
                layout = "meat"
            else:
                layout = "fish"
            records.append(parse_record(words, word, next_y, layout))

    codes = [record["source_record_id"] for record in records]
    if len(records) != 528 or len(set(codes)) != 528:
        raise ValueError(f"Expected 528 distinct IFCT food codes; got {len(records)} rows, {len(set(codes))} codes")
    return records


def main():
    records = extract_records()
    OUTPUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    complete = sum(row["verification_status"] == "verified" for row in records)
    print(f"Wrote {len(records)} IFCT 2017 records ({complete} with all core nutrients, {len(records)-complete} incomplete) to {OUTPUT}")


if __name__ == "__main__":
    main()
