# IFCT 2017 Database Expansion Report

## Outcome

The local SQLite database now contains **805 distinct foods**, up from 500. The import added **305 new IFCT-backed foods**. It also preserved all **528 IFCT 2017 source food records** in `food_source_records` so that entries without all nutrients required by the current calculator remain visible for auditing without being treated as calculable foods.

The requested target of 500 new, calculable IFCT foods was **not reached**. There are 305 new calculable foods, a shortfall of **195**. Of the 528 IFCT records, 306 contain the complete core nutrient set required by the current schema; one matched an existing food and was not duplicated. The other 222 records lack one or more required core nutrients and were kept out of the calculator catalog. No missing value was replaced with zero or an estimate.

## Counts

| Measure | Result |
| --- | ---: |
| Foods before import | 500 |
| Foods after import | 805 |
| New foods added | 305 |
| IFCT source records preserved | 528 |
| IFCT records with all calculator-required core nutrients | 306 |
| IFCT records linked to an existing food | 1 |
| IFCT records incomplete for the calculator | 222 |
| Duplicate catalog names created | 0 |
| Existing users / predictions / food logs | 3 / 2 / 11 (unchanged) |

The IFCT source archive contains **519 raw records** and **9 prepared egg records** (6 boiled, 3 omelet). All 305 IFCT foods added to the calculator catalog have the core nutrients required by the existing schema and are marked as raw ingredients. The archive also records the IFCT category for each row.

After expansion, cuisine-scope counts in `foods` are **400 Indian**, **390 international**, and **15 shared ingredients**. These classifications are the catalog metadata; they are not a claim that the IFCT covers all those records.

## Nutrition sources represented in the food catalog

| Source label | Food records |
| --- | ---: |
| USDA FoodData Central SR Legacy (April 2018) | 418 |
| IFCT 2017 | 305 |
| Indian Nutrient Databank (INDB) | 52 |
| USDA FoodData Central SR Legacy | 18 |
| USDA FoodData Central FNDDS | 10 |
| Sarkar et al., JPP 2018 | 2 |
| **Total** | **805** |

The 528 IFCT rows are separately stored in `food_source_records`; counts above refer to foods usable by the application’s existing calculator.

## Extraction and data handling

- The source is the IFCT 2017 proximate-composition table, which gives values per 100 g edible portion. Only values available in that table were extracted.
- The source table reports energy in kJ. It is converted to kcal as `kJ / 4.184`; the imported record retains the conversion method and source units.
- IFCT available carbohydrate is stored in the app’s existing carbohydrate field and documented as available carbohydrate. It should not be interpreted as USDA total carbohydrate.
- For printed mean ± standard deviation cells, the table mean was retained; the standard deviation was not stored in the existing schema.
- Missing nutrient cells remain `null` in the source archive. The current `foods` schema requires calories, protein, carbohydrate, fat, and fibre, so any IFCT record missing one of those values is not made selectable for nutrition calculation.
- Exact catalog-name matching linked an overlap to its existing record without replacing that record’s nutrition. No USDA or INDB food values were overwritten.
- Source-backed IFCT nutrients are marked `verified` to distinguish them from incomplete rows. This means the values were transcribed from the cited source table; it does not mean this project independently laboratory-tested them.

## Schema and reproducibility

The existing `foods` table was retained. A backward-compatible `food_source_records` table stores publisher, source code, original food label, scientific name, category, preparation state, reference basis, units, nutrient JSON, verification status, method, and source URL. Its `food_id` is nullable and uses `ON DELETE SET NULL`.

To reproduce or update the local import:

```powershell
.\.venv\Scripts\python.exe database\extract_ifct2017.py
.\.venv\Scripts\python.exe database\import_ifct2017.py
```

The importer validates the expected 528 unique source codes, uses a transaction, avoids duplicate food names, preserves existing food values, and is idempotent. A second run added zero foods and zero source rows.

## Backup, integrity, and application checks

- Backup: `food_calorie_backup_before_ifct_expansion.db`; it retains the original 500 foods, 3 users, 2 predictions, and 11 food logs.
- Expanded database: SQLite `integrity_check` returned `ok`; `foreign_key_check` returned no errors.
- Frontend production build: `npm run build` passed.
- Python test suite: **168 passed, 16 failed**. The same 16 failures were present in the pre-import run. They are existing mismatches: twelve tests expect API auth failures as 401 while the app redirects with 302; one expects 73 foods although the pre-import database already contained 500; logout has the same 401/302 expectation mismatch; two nutrition-data tests flag the pre-existing Tomato Atwater variance and Coconut Chutney source-label expectation. No failing test identified the IFCT import.

## Source and permission notes

Source: [ICMR–National Institute of Nutrition, Indian Food Composition Tables 2017](https://www.nin.res.in/ebooks/IFCT2017_16122024.pdf). The source describes 528 foods and 151 food components; this project imported the proximate-composition food table, not every component table in the book.

The IFCT publication’s copyright notice permits personal-use reproduction with full acknowledgement and says electronic storage or reproduction for creating a product requires prior written permission. This copy is being used for the user’s local demonstration. Do not redistribute the extracted dataset or deploy it as a product without obtaining the required written permission from NIN and confirming the applicable terms for any other source datasets.
