"""Step 1: Reproducible download and extraction of NCEA RSN ARD (Open).

Downloads:
- NCEA_River_Surveillance_Network_ARD_Open.zip (~12.06 MB)
- NCEA River Surveillance Network ARD Open - Data Dictionary.ods

Source: Environment Agency / Defra Data Services Platform
Licence: Open Government Licence v3.0
Attribution: (c) Environment Agency copyright and/or database right 2025.
"""

from __future__ import annotations

import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE_URL = (
    "https://environment.data.gov.uk/api/datasets/"
    "68444e44-461e-45f8-a7f8-d5296eaf2da9/files"
)

FILES = {
    "NCEA_River_Surveillance_Network_ARD_Open.zip": (
        f"{BASE_URL}/NCEA_River_Surveillance_Network_ARD_Open.zip/download"
    ),
    "NCEA River Surveillance Network ARD Open - Data Dictionary.ods": (
        f"{BASE_URL}/"
        "NCEA%20River%20Surveillance%20Network%20ARD%20Open%20-%20Data%20Dictionary.ods"
        "/download"
    ),
}

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def download_file(url: str, dest: Path, force: bool = False) -> None:
    if dest.exists() and dest.stat().st_size > 0 and not force:
        print(f"[skip] {dest.name} already exists ({dest.stat().st_size:,} bytes)")
        return
    print(f"[get]  {url} -> {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (NCEA-RSN-Analysis)"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Unexpected HTTP {resp.status} for {url}")
        data = resp.read()
    dest.write_bytes(data)
    print(f"[ok]   Saved {dest.name} ({len(data):,} bytes)")


def extract_zip(zip_path: Path, out_dir: Path) -> list[str]:
    print(f"[unzip] Extracting {zip_path.name} -> {out_dir}")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(out_dir)
        members = zf.namelist()
    csvs = sorted(m for m in members if m.lower().endswith(".csv"))
    print(f"[ok]   Extracted {len(members)} entries ({len(csvs)} CSV files)")
    return csvs


def parse_ods_notes(ods_path: Path) -> dict:
    """Extract Readme and TOC sheets from the Data Dictionary ODS via stdlib XML."""
    ns = {
        "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    }
    parsed: dict[str, list[list[str]]] = {}
    with zipfile.ZipFile(ods_path, "r") as ozf:
        root = ET.fromstring(ozf.read("content.xml"))
    for sheet in root.findall(".//table:table", ns):
        name = sheet.attrib.get(f"{{{ns['table']}}}name", "")
        if name not in {"Readme", "TOC", "ChangeLog"}:
            continue
        rows_out: list[list[str]] = []
        for row in sheet.findall("table:table-row", ns):
            cells = []
            for cell in row.findall("table:table-cell", ns):
                txt = " ".join("".join(p.itertext()) for p in cell.findall("text:p", ns)).strip()
                rep = int(cell.attrib.get(f"{{{ns['table']}}}number-columns-repeated", "1"))
                if txt:
                    cells.extend([txt] * min(rep, 3))
            if cells:
                rows_out.append(cells)
        parsed[name] = rows_out
    return {
        "source_dataset_url": "https://environment.data.gov.uk/dataset/21763290-f395-4ca1-bcf6-884c2e7548d4",
        "licence": "Open Government Licence v3.0",
        "attribution": "© Environment Agency copyright and/or database right 2025. All rights reserved.",
        "sheets": parsed,
    }


def main() -> int:
    force = "--force" in sys.argv
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for fname, url in FILES.items():
        download_file(url, RAW_DIR / fname, force=force)

    zip_path = RAW_DIR / "NCEA_River_Surveillance_Network_ARD_Open.zip"
    csvs = extract_zip(zip_path, RAW_DIR)

    ods_path = RAW_DIR / "NCEA River Surveillance Network ARD Open - Data Dictionary.ods"
    notes = parse_ods_notes(ods_path)
    notes["extracted_csvs"] = csvs

    notes_path = PROCESSED_DIR / "data_dictionary_notes.json"
    notes_path.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[ok]   Wrote {notes_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
