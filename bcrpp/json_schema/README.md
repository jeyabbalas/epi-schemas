# BCRPP Data Dictionary — JSON Schema

JSON Schema (Draft 2020-12) rendering of the Breast Cancer Risk Prediction Project
(BCRPP) data dictionary (`../original/BCRPP_DataDictionary_V2_2024.xlsx`, Version 2,
April 19 2024). The schemas both **document** every variable and serve as a
**validation** layer for harmonized cohort data delivered as a JSON array of records.

## Tables

Each of the four data tables is described by one top-level schema whose instance is an
**array of objects** (one object = one record/row):

| Table | Schema | Grain (1 row = …) |
|---|---|---|
| CORE | `core/core.schema.json` | participant × questionnaire / record cycle |
| MAMMOGRAPHIC_DENSITY | `mammographic_density/mammographic_density.schema.json` | one mammogram / density assessment |
| INCIDENT_BREAST_CANCER | `incident_breast_cancer/incident_breast_cancer.schema.json` | one participant (1st & 2nd primary stored wide) |
| COHORT_METADATA | `cohort_metadata/cohort_metadata.schema.json` | one cohort / study definition |

`subject_id` was added to MAMMOGRAPHIC_DENSITY and INCIDENT_BREAST_CANCER (it is not in
the source for those sheets) so they can be linked to CORE. COHORT_METADATA is keyed by
`study_id` (the two-digit prefix of `subject_id`) and has no subject-level id.

## Layout & composition

Within each table the variables are grouped by the dictionary's **Category** column, and
each category is a **separate object schema** under `categories/`. The table schema
combines them:

```jsonc
"items": {
  "type": "object",
  "allOf": [ {"$ref": "categories/identification.json"}, … ,
             { /* if/then skip-pattern blocks */ } ],
  "unevaluatedProperties": false      // rejects any undeclared column
}
```

- Category files use `properties` + `required` only — they **do not** set
  `additionalProperties:false` (that would make them reject each other's properties under
  `allOf`). The single `unevaluatedProperties:false` on the combined record forbids unknown
  columns; it works because Draft 2020-12 lets `unevaluatedProperties` see through `allOf`,
  `$ref`, and `if/then`.
- Every file has an absolute `$id` under the base `https://epi-schemas.bcrpp/` whose path
  mirrors the on-disk path, so relative `$ref`s (e.g. `../../common/defs.json`) resolve
  correctly. `common/defs.json` holds the few invariant shared building blocks
  (`missing3`=888, `missing4`=8888, `subject_id`, `date_ddmmyyyy`).
- All columns are `required`: missingness is encoded **in-band via sentinels**, never by
  omitting a column.

```
common/defs.json
core/core.schema.json                 + core/categories/*.json            (11)
mammographic_density/…schema.json     + …/categories/*.json               (2)
incident_breast_cancer/…schema.json   + …/categories/*.json               (3)
cohort_metadata/…schema.json          + …/categories/*.json               (10)
```

## Value-encoding conventions

| Kind | Pattern |
|---|---|
| Coded / categorical | `oneOf` of integer `const`s, each with a human-readable `title` (+ sentinel branches). |
| Continuous / integer with sentinels | `anyOf`: a numeric branch with plausibility `minimum`/`maximum` **and** `not:{enum:[<that field's sentinels>]}`, plus one `const` branch per sentinel. The `not` makes the real-value range and the sentinels disjoint by construction. |
| Calendar year | integer `[1850‒2030]` (per field) + `7777` (NA, where defined) + `8888` (missing). |
| Full date | `string` matching `dd/mm/yyyy`; the sentinel `08/08/8000` matches the pattern by design (documented in `$comment`, not a separate branch). |
| Free text | `type:string` (e.g. `*_other`, `*_detail`). |
| `study_id` | `oneOf` of **string** consts `"01"`…`"24"` (leading zeros are significant). |

Original source coding text is preserved in each field's `$comment`; titles are
standardised (e.g. "Missing/Unknown" for 888 even where the source wrote "DK").

### Sentinels

`888`/`8888` = Missing/Unknown · `777`/`7777` = population-level Not Applicable ·
`666` = record-level N/A · `08/08/8000` = missing date. **Meanings are per-variable**
(e.g. `777` = "Nondrinker" for alcohol fields, "Nonparous" for pregnancy fields, "Never
user" for HRT) and are encoded as the `title` on each sentinel branch. Only fields that
the dictionary actually gives a sentinel receive one — e.g. `age`, `sex`, `baseline`,
`Status`, and most COHORT_METADATA `*_def` fields have **no** missing code and none was
invented.

## Enforced skip patterns (cross-field `if/then`)

The major *structural* skip patterns are enforced at the table level. Each `if` includes
`required:[trigger]` to avoid vacuous application.

**CORE**
- `parous=0` ⇒ all `age_preg1..10`, `breastfeed`, `breastfeed_dur`, `breastfeed_dur_b1..10` = `777`.
- `parous=1` and `parity < N` ⇒ `age_pregN` = `666` and `breastfeed_dur_bN` = `666` (N=2..10).
- `meno_status=2` (premenopausal) ⇒ `meno_age`=`777`, `meno_reason`=`777`, and `hrt_dur`/`hrtep_dur`/`hrteonly_dur` ∈ {666,777,888}.
- `hrtuse/_ep/_eonly = 0` (never user) ⇒ corresponding `hrt*_dur` = `777`.
- `alcohol_status=4` ⇒ alcohol init/amt/dur/stop = `777`; `alcohol_status=1` ⇒ `alcohol_stop`=`666`.
- `smoking_status=4` ⇒ smoking init/amt/dur/stop = `777`; `smoking_status=1` ⇒ `smoking_stop`=`666`.
- `ocuse_ever=0` ⇒ `ocuse_dur/start/stop`=`777`; `ocuse_current=1` ⇒ `ocuse_stop`=`666`.
- `screen_ever=0` ⇒ `screen_start`=`777`, `lastscreen_year`=`7777`.
- `othcontracep_ever=0` ⇒ `othcontracep_current`=`777`.
- `BBD_history=0` or `BBD_number < j` ⇒ `BBD_typej`=`777`, `BBD_yearj`=`7777`.

**INCIDENT_BREAST_CANCER**
- `dxdate_primary2=7777` (no 2nd primary) ⇒ all 14 other `*_primary2` fields = `777`.

**Documented but NOT enforced** (soft consistency / under-specified in source): family-history
"should be 0" rules (`sisters=0 ⇒ brCancerSis=0`, etc.), `parous=0 ⇒ parity=0`, `sizecat`↔`size`,
biopsy/detection-detail gates, and the `*_def = Other ⇒ *_other` text rules. These appear in
field `description`/`$comment` only.

## Known source issues handled

- `alcohol_def` (META) lists code **4 twice** and skips **5** → encoded as the literal valid
  codes `{1,2,3,4,6}` with a `$comment`; confirm intended numbering with the data manager.
- `study_site` label is the placeholder `CX` → it is country; codes 1‒18 + 888.
- `MamMenoStat` coding (1=Pre, 2=Post) is **inverted** vs CORE `meno_status` (1=Post, 2=Pre) —
  each kept verbatim.
- `BBD_number` is top-coded (`5` = ">4") → enum, not a free integer.
- Fields typed "Date" that are really 4-digit years (`birth_year`, `MamYear`, `BBD_year2/3/4`,
  `dxdate_*`) are modeled as integer years.
- `NonDArea_A` (non-dense breast area, cm²) can realistically reach 777‒888, colliding with its
  3-digit sentinels — flagged as a dictionary defect in `$comment`; the exact values 777.0/888.0
  are treated as sentinels.

## Validate / audit

```bash
pip install "jsonschema>=4.18"
python3 validate.py          # meta-validates all schemas + runs PASS/FAIL fixtures
python3 audit_coverage.py    # confirms every source variable maps 1:1 to a schema property
```

`validate.py` builds a `referencing.Registry` from every file's `$id` and validates sample
records per table (valid baselines, undeclared-column rejection, and each enforced skip pattern).
`audit_coverage.py` re-parses the source workbook (stdlib only) and checks exact coverage.

## Open items to confirm with the data provider

1. `alcohol_def` numbering — literal `{1,2,3,4,6}` (current) vs renumbered `1‒6`.
2. Free-text-with-sentinel fields (`ThreshPkg_detail`, `VolDenSoftware_detail`) — whether the
   export carries the sentinels as string tokens `"777"`/`"888"` (assumed) or as integers.
3. `age` (CORE) — confirmed never delivered as missing (no sentinel was added).
4. `ki67_primary1/2` — kept as integer percent per the dictionary; flag if real data has decimals.
5. Plausibility `minimum`/`maximum` bounds reject the impossible, not the merely rare; adjust if a
   cohort legitimately exceeds them.
