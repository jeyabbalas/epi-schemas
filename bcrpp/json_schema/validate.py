#!/usr/bin/env python3
"""Validation harness for the BCRPP JSON Schemas (Draft 2020-12).

Loads every schema file into a referencing.Registry (keyed by its absolute $id),
meta-validates each schema, and runs behavioural PASS/FAIL fixtures per table.

Usage:  python3 validate.py
Requires: jsonschema >= 4.18  (pip install "jsonschema>=4.18")
"""
import json
import sys
from pathlib import Path

from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent


# --------------------------------------------------------------------------- #
# Registry wiring
# --------------------------------------------------------------------------- #
def schema_docs():
    """Yield (path, doc) for every *.json file that is a schema (has $id)."""
    for path in sorted(ROOT.glob("**/*.json")):
        doc = json.loads(path.read_text())
        if isinstance(doc, dict) and "$id" in doc:
            yield path, doc


def build_registry():
    resources = [
        (doc["$id"], Resource.from_contents(doc, default_specification=DRAFT202012))
        for _, doc in schema_docs()
    ]
    return Registry().with_resources(resources)


def meta_validate():
    ok = True
    for path, doc in schema_docs():
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # noqa: BLE001
            ok = False
            print(f"  META-FAIL {path.relative_to(ROOT)} -> {exc}")
    return ok


REGISTRY = None  # lazily initialised


def errors_for(table_file, instance):
    global REGISTRY
    if REGISTRY is None:
        REGISTRY = build_registry()
    schema = json.loads((ROOT / table_file).read_text())
    validator = Draft202012Validator(schema, registry=REGISTRY)
    return sorted(validator.iter_errors(instance), key=lambda e: list(e.json_path))


# --------------------------------------------------------------------------- #
# Fixture runner
# --------------------------------------------------------------------------- #
_PASSED = 0
_FAILED = 0


def check(name, table_file, instance, should_pass):
    """Validate one instance (array of records) and compare to expectation."""
    global _PASSED, _FAILED
    errs = errors_for(table_file, instance)
    passed = not errs
    good = passed == should_pass
    status = "ok " if good else "XX "
    verdict = "PASS" if passed else "FAIL"
    want = "PASS" if should_pass else "FAIL"
    print(f"  [{status}] {name}: got {verdict}, want {want}")
    if not good:
        for e in errs[:4]:
            print(f"          - /{'/'.join(map(str, e.absolute_path))}: {e.message}")
    if good:
        _PASSED += 1
    else:
        _FAILED += 1


# --------------------------------------------------------------------------- #
# CORE baseline record (a parous, postmenopausal, current-drinker participant)
# --------------------------------------------------------------------------- #
def core_record():
    return {
        # identification
        "subject_id": "16_0001234", "id": "NHS_1234", "record_date": "15/06/2010",
        "qcycle": 0, "baseline": 1,
        # censoring
        "lastfup": 2018, "lastfup_reason": 1,
        # status
        "Status": 0,
        # demographics
        "birth_year": 1950, "sex": 0, "age": 60, "race": 1, "ethnicity": 0,
        "education": 4, "AJAncestry": 0,
        # anthropometry
        "height": 165.0, "weight": 65.0, "bmi": 23.9, "waist": 80.0, "hip": 100.0,
        "whr": 0.8, "bmi_earlyadult": 21.0,
        # alcohol & tobacco  (alcohol_status=1 current -> alcohol_stop=666)
        "alcohol_status": 1, "alcohol_init": 20, "alcohol_amt": 5.0,
        "alcohol_stop": 666, "alcohol_dur": 40.0,
        "smoking_status": 2, "smoking_init": 18, "smoking_amt": 0.0,
        "smoking_dur": 10.0, "smoking_stop": 35,
        # family health history
        "fhx_fdr_brca": 0, "sisters": 2, "brCancerSis": 0, "daughters": 1,
        "brCancerDau": 0, "brCancerMom": 0, "brCancerDad": 0, "FHisFstBC": 0,
        "FHisFstBCNr": 0, "fam1grBC50": 0, "ovCancerSis": 0, "ovCancerDau": 0,
        "ovCancerMom": 0, "FHisFstOC": 0, "FHisFstOCNr": 0, "fam1grOC50": 0,
        # personal health history  (BBD_number=2 -> slots 3,4 NA)
        "Biopsies_yesno": 1, "Biopsies_number": 1, "BBD_history": 1, "BBD_number": 2,
        "BBD_type1": 1, "BBD_year1": 2000, "BBD_type2": 2, "BBD_year2": 2005,
        "BBD_type3": 777, "BBD_year3": 7777, "BBD_type4": 777, "BBD_year4": 7777,
        # reproductive history  (parous=1, parity=2 -> preg/birth 3..10 = 666)
        "agemenarche": 13.0, "parous": 1, "age_preg1": 25.0, "parity": 2,
        "age_preg2": 28.0, "age_preg3": 666, "age_preg4": 666, "age_preg5": 666,
        "age_preg6": 666, "age_preg7": 666, "age_preg8": 666, "age_preg9": 666,
        "age_preg10": 666,
        "breastfeed": 1, "breastfeed_dur": 12.0, "breastfeed_dur_b1": 6.0,
        "breastfeed_dur_b2": 6.0, "breastfeed_dur_b3": 666, "breastfeed_dur_b4": 666,
        "breastfeed_dur_b5": 666, "breastfeed_dur_b6": 666, "breastfeed_dur_b7": 666,
        "breastfeed_dur_b8": 666, "breastfeed_dur_b9": 666, "breastfeed_dur_b10": 666,
        "ocuse_ever": 1, "ocuse_current": 0, "ocuse_dur": 24.0, "ocuse_start": 22.0,
        "ocuse_stop": 26.0,
        "othcontracep_ever": 0, "othcontracep_current": 777,
        "meno_status": 1, "meno_age": 50.0, "meno_reason": 1,
        "hrtuse": 1, "hrt_dur": 24.0, "hrtuse_ep": 1, "hrtep_dur": 24.0,
        "hrtuse_eonly": 0, "hrteonly_dur": 777,
        # physical activity
        "pa_mets": 20.0, "pa_pct": 50,
        # screening history
        "screen_ever": 1, "screen_start": 45.0, "lastscreen_year": 2017,
    }


def run_core_fixtures():
    f = "core/core.schema.json"
    print("CORE fixtures:")

    # (a) fully-populated valid record
    check("valid baseline record", f, [core_record()], True)

    # (b) undeclared column -> rejected by unevaluatedProperties:false
    bad = core_record(); bad["foo"] = 1
    check("undeclared column 'foo'", f, [bad], False)

    # nonparous record: every pregnancy/breastfeeding field must be 777
    nullip = core_record()
    nullip.update(parous=0, parity=0, age_preg1=777, age_preg2=777, age_preg3=777,
                  age_preg4=777, age_preg5=777, age_preg6=777, age_preg7=777,
                  age_preg8=777, age_preg9=777, age_preg10=777, breastfeed=777,
                  breastfeed_dur=777, breastfeed_dur_b1=777, breastfeed_dur_b2=777,
                  breastfeed_dur_b3=777, breastfeed_dur_b4=777, breastfeed_dur_b5=777,
                  breastfeed_dur_b6=777, breastfeed_dur_b7=777, breastfeed_dur_b8=777,
                  breastfeed_dur_b9=777, breastfeed_dur_b10=777)
    check("nonparous (all preg=777)", f, [nullip], True)
    bad = dict(nullip); bad["age_preg2"] = 666
    check("nonparous but age_preg2=666", f, [bad], False)

    # parity=1: age_preg2..10 and breastfeed_dur_b2..10 must be 666; b1/preg1 real
    p1 = core_record()
    p1.update(parity=1, age_preg2=666, breastfeed_dur_b2=666)  # 3..10 already 666
    check("parity=1 (age_preg2=666)", f, [p1], True)
    bad = dict(p1); bad["age_preg2"] = 120  # a real age where 666 is required
    check("parity=1 but age_preg2=120 (real)", f, [bad], False)

    # premenopausal: meno_age/reason=777, HRT durations must be sentinels
    premeno = core_record()
    premeno.update(meno_status=2, meno_age=777, meno_reason=777,
                   hrtuse=0, hrt_dur=777, hrtuse_ep=0, hrtep_dur=777,
                   hrtuse_eonly=0, hrteonly_dur=777)
    check("premenopausal (meno_age=777, HRT=777)", f, [premeno], True)
    bad = dict(premeno); bad["meno_age"] = 48.0
    check("premenopausal but meno_age=48 (real)", f, [bad], False)

    # sentinel round-trip on a continuous field (alcohol_amt: real | 777 | 888)
    for val, want in [(400.0, True), (777, True), (888, True), (666, False)]:
        rec = core_record(); rec["alcohol_amt"] = val
        check(f"alcohol_amt={val}", f, [rec], want)

    # date + subject_id patterns
    rec = core_record(); rec["record_date"] = "08/08/8000"
    check("record_date=08/08/8000 (missing sentinel)", f, [rec], True)
    rec = core_record(); rec["record_date"] = "2010-06-15"
    check("record_date ISO format (wrong)", f, [rec], False)
    rec = core_record(); rec["subject_id"] = "99_x"
    check("subject_id study code 99 (invalid)", f, [rec], False)


# --------------------------------------------------------------------------- #
# MAMMOGRAPHIC_DENSITY
# --------------------------------------------------------------------------- #
def mammo_record():
    return {
        "subject_id": "16_0001234",
        "Mam_Qdate": "15/06/2010", "MamYear": 2010, "MamAge": 55.0, "MamBMI": 24.0,
        "MamMenoStat": 2, "MamHRTCurrent": 0, "MamType": 1, "MamProcess": 2,
        "ThreshPkg": 1, "ThreshPkg_detail": "777", "VolDenSoftware": 1,
        "VolDenSoftware_detail": "777", "PDArea_A": 25.5, "DenArea_A": 45.0,
        "NonDArea_A": 200.0, "MamDensity": 3,
    }


def run_mammo_fixtures():
    f = "mammographic_density/mammographic_density.schema.json"
    print("\nMAMMOGRAPHIC_DENSITY fixtures:")
    check("valid baseline record", f, [mammo_record()], True)
    bad = mammo_record(); bad["foo"] = 1
    check("undeclared column 'foo'", f, [bad], False)
    rec = mammo_record(); rec["NonDArea_A"] = 900.0
    check("NonDArea_A=900 (large real value)", f, [rec], True)
    rec = mammo_record(); rec["NonDArea_A"] = 777
    check("NonDArea_A=777 (NA sentinel)", f, [rec], True)
    rec = mammo_record(); rec["PDArea_A"] = 150
    check("PDArea_A=150 (out of 0-100 range)", f, [rec], False)
    rec = mammo_record(); rec["MamDensity"] = 5
    check("MamDensity=5 (not a BIRADS code)", f, [rec], False)
    rec = mammo_record(); rec["Mam_Qdate"] = "08/08/8000"
    check("Mam_Qdate=08/08/8000 (missing sentinel)", f, [rec], True)


# --------------------------------------------------------------------------- #
# INCIDENT_BREAST_CANCER
# --------------------------------------------------------------------------- #
def incident_record_one_primary():
    """A case with a single primary: dxdate_primary2=7777 -> all *_primary2=777."""
    return {
        "subject_id": "16_0001234",
        "dxdate_primary1": 2015, "detection_primary1": 1,
        "detection_detail_primary1": 1, "invasive_primary1": 1,
        "dxdate_primary2": 7777, "detection_primary2": 777,
        "detection_detail_primary2": 777, "invasive_primary2": 777,
        "laterality_primary2": 777, "lateralityTime_primary2": 777,
        "stage_primary1": 2, "grade_primary1": 2, "size_primary1": 18.0,
        "sizecat_primary1": 1, "er_primary1": 1, "pr_primary1": 1,
        "her2_primary1": 0, "ki67_primary1": 15, "ki67cat_primary1": 1,
        "stage_primary2": 777, "grade_primary2": 777, "size_primary2": 777,
        "sizecat_primary2": 777, "er_primary2": 777, "pr_primary2": 777,
        "her2_primary2": 777, "ki67_primary2": 777, "ki67cat_primary2": 777,
    }


def incident_record_two_primaries():
    rec = incident_record_one_primary()
    rec.update(dxdate_primary2=2018, detection_primary2=1,
               detection_detail_primary2=1, invasive_primary2=1,
               laterality_primary2=0, lateralityTime_primary2=3,
               stage_primary2=1, grade_primary2=1, size_primary2=12.0,
               sizecat_primary2=1, er_primary2=1, pr_primary2=1,
               her2_primary2=0, ki67_primary2=10, ki67cat_primary2=0)
    return rec


def run_incident_fixtures():
    f = "incident_breast_cancer/incident_breast_cancer.schema.json"
    print("\nINCIDENT_BREAST_CANCER fixtures:")
    check("valid one-primary record", f, [incident_record_one_primary()], True)
    bad = incident_record_one_primary(); bad["foo"] = 1
    check("undeclared column 'foo'", f, [bad], False)
    bad = incident_record_one_primary(); bad["er_primary2"] = 1
    check("no 2nd primary but er_primary2=1", f, [bad], False)
    check("valid two-primary record", f, [incident_record_two_primaries()], True)
    rec = incident_record_two_primaries(); rec["er_primary2"] = 888
    check("two-primary, er_primary2=888 (missing allowed)", f, [rec], True)
    rec = incident_record_one_primary(); rec["ki67_primary1"] = 150
    check("ki67_primary1=150 (out of 0-100)", f, [rec], False)
    rec = incident_record_one_primary(); rec["dxdate_primary1"] = 8888
    check("dxdate_primary1=8888 (missing sentinel)", f, [rec], True)


# --------------------------------------------------------------------------- #
# COHORT_METADATA
# --------------------------------------------------------------------------- #
def metadata_record():
    return {
        "study_id": "16", "study_site": 17,
        "fhx_def": 2,
        "menoage_def": 1, "menoage_other": "",
        "ajancestry_def": 1,
        "preg_def": 7,
        "biopsynum_def": 1, "biopsynum_other": "",
        "pa_mets_def": 1, "pa_pct_def": 1,
        "smoker_def": 4, "smoker_def_other": "",
        "alcohol_def": 1, "alcohol_def_other": "",
        "second_primary_def": "SEER", "ki67_cat_def": 1, "ki67_cat_def_other": "",
    }


def run_metadata_fixtures():
    f = "cohort_metadata/cohort_metadata.schema.json"
    print("\nCOHORT_METADATA fixtures:")
    check("valid baseline record", f, [metadata_record()], True)
    bad = metadata_record(); bad["foo"] = 1
    check("undeclared column 'foo'", f, [bad], False)
    rec = metadata_record(); rec["study_id"] = "99"
    check("study_id=99 (not a study code)", f, [rec], False)
    rec = metadata_record(); rec["study_id"] = 16
    check("study_id=16 as integer (must be string)", f, [rec], False)
    rec = metadata_record(); rec["alcohol_def"] = 4
    check("alcohol_def=4 (overloaded but valid)", f, [rec], True)
    rec = metadata_record(); rec["alcohol_def"] = 5
    check("alcohol_def=5 (absent code in source)", f, [rec], False)
    rec = metadata_record(); rec["menoage_def"] = 888
    check("menoage_def=888 (no missing code defined)", f, [rec], False)
    rec = metadata_record(); rec["study_site"] = 888
    check("study_site=888 (missing allowed)", f, [rec], True)


# --------------------------------------------------------------------------- #
def main():
    print("Meta-validating all schemas...")
    if not meta_validate():
        print("Meta-validation FAILED.")
        return 1
    n = sum(1 for _ in schema_docs())
    print(f"  all {n} schema files are well-formed.\n")

    run_core_fixtures()
    run_mammo_fixtures()
    run_incident_fixtures()
    run_metadata_fixtures()

    print(f"\nFixtures: {_PASSED} ok, {_FAILED} unexpected")
    return 1 if _FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
