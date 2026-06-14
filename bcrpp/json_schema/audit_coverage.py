#!/usr/bin/env python3
"""Audit that every variable in the source Excel data dictionary is covered by
exactly one schema property (and vice versa), per table.

Parses the workbook with the Python standard library only (xlsx = zipped XML),
so no pandas/openpyxl is required.

Usage:  python3 audit_coverage.py
"""
import glob
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent                 # .../bcrpp/json_schema
SOURCE = ROOT.parent / "original" / "BCRPP_DataDictionary_V2_2024.xlsx"

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"

# sheet name -> (schema sub-directory, properties added beyond the source)
TABLES = {
    "CORE": ("core", set()),
    "MAMMOGRAPHIC DENSITY": ("mammographic_density", {"subject_id"}),
    "INCIDENT BREAST CANCER": ("incident_breast_cancer", {"subject_id"}),
    "META-DATA": ("cohort_metadata", set()),
}


def _col(ref):
    letters = "".join(c for c in ref if c.isalpha())
    n = 0
    for c in letters:
        n = n * 26 + (ord(c) - 64)
    return n - 1


def source_variables():
    z = zipfile.ZipFile(SOURCE)
    strings = [
        "".join(t.text or "" for t in si.iter(NS + "t"))
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(NS + "si")
    ]
    rels = {
        r.get("Id"): r.get("Target")
        for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).iter(PR + "Relationship")
    }
    sheets = [
        (s.get("name"), rels[s.get(RNS + "id")])
        for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet")
    ]

    def value(c):
        t = c.get("t")
        if t == "s":
            v = c.find(NS + "v")
            return strings[int(v.text)] if v is not None else ""
        if t == "inlineStr":
            return "".join(x.text or "" for x in c.iter(NS + "t"))
        v = c.find(NS + "v")
        return v.text if v is not None else ""

    out = {}
    for name, target in sheets:
        names, seen_header = [], False
        for row in ET.fromstring(z.read("xl/" + target)).iter(NS + "row"):
            cells = {_col(c.get("r")): value(c) for c in row.findall(NS + "c")}
            if (cells.get(0) or "").strip() == "Category":   # the true header row
                seen_header = True
                continue
            if not seen_header:                              # skip any title rows
                continue
            var = (cells.get(1) or "").strip()
            if var:
                names.append(var)
        out[name] = names
    return out


def schema_properties(subdir):
    props = set()
    for f in glob.glob(str(ROOT / subdir / "categories" / "*.json")):
        props |= set(json.load(open(f)).get("properties", {}).keys())
    return props


def main():
    src = source_variables()
    all_ok = True
    for sheet, (subdir, added) in TABLES.items():
        names = src[sheet]
        sset = set(names)
        props = schema_properties(subdir)
        expected = sset | added
        missing = expected - props
        extra = props - expected
        dup = sorted({x for x in sset if names.count(x) > 1})
        ok = not (missing or extra or dup)
        all_ok &= ok
        flag = "OK exact coverage" if ok else "DISCREPANCY"
        print(f"{sheet:24s} source={len(sset):3d} schema={len(props):3d} "
              f"added={sorted(added)}  {flag}")
        if missing:
            print("   MISSING from schema:", sorted(missing))
        if extra:
            print("   EXTRA in schema:", sorted(extra))
        if dup:
            print("   DUPLICATE source names:", dup)
    print("\nRESULT:", "ALL TABLES FULLY COVERED" if all_ok else "DISCREPANCIES FOUND")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
