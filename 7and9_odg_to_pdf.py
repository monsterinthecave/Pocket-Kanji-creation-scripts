"""
odg_to_pdf.py
-------------
Converts volume_XX.odg and/or mini_volume_XX.odg files to PDF
using LibreOffice headless.

Usage:
  py odg_to_pdf.py
  -> choose volumes, minis, or both
  -> enter 1  or  1-3  or  1-89
"""

import os
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent if "__file__" in dir() else Path.cwd()
ODG_DIR = ROOT / "output_volumes"
MINI_DIR = ROOT / "output_minis"
PDF_DIR = ROOT / "output_pdfs"
MINI_PDF_DIR = ROOT / "output_mini_pdfs"

SOFFICE_CANDIDATES = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    shutil.which("soffice"),
    shutil.which("soffice.exe"),
]


def find_soffice():
    for p in SOFFICE_CANDIDATES:
        if p and Path(p).exists():
            return str(p)
    return None


def convert_one(odg_path: Path, out_dir: Path, soffice: str) -> bool:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        soffice,
        "--headless",
        "--convert-to", "pdf",
        "--outdir", str(out_dir),
        str(odg_path),
    ]
    print(f"  Converting {odg_path.name} ...")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        print(f"  ERROR: {r.stderr or r.stdout}")
        return False
    pdf_path = out_dir / (odg_path.stem + ".pdf")
    if pdf_path.exists():
        print(f"  -> {pdf_path}")
        return True
    print(f"  WARNING: expected {pdf_path} was not created")
    return False


def main():
    print("=" * 60)
    print("Kanji Zine - ODG -> PDF")
    print("=" * 60)

    soffice = find_soffice()
    if not soffice:
        print("ERROR: LibreOffice (soffice) not found.")
        print("Install LibreOffice or add it to PATH.")
        return

    print(f"Using: {soffice}")
    print()
    print("What to convert?")
    print("  1  volumes only   (output_volumes -> output_pdfs)")
    print("  2  minis only     (output_minis -> output_mini_pdfs)")
    print("  3  both")
    choice = input("Choice [1/2/3]: ").strip() or "1"

    do_vol = choice in ("1", "3")
    do_mini = choice in ("2", "3")

    print()
    print("Enter volume number(s):  1  |  1-3  |  1-89")
    user = input("Volume(s): ").strip()
    if "-" in user:
        start, end = map(int, user.split("-"))
    else:
        start = end = int(user)
    start = max(1, start)
    end = min(89, end)

    ok = fail = 0

    if do_vol:
        if not ODG_DIR.is_dir():
            print(f"SKIP volumes: {ODG_DIR} not found")
        else:
            print("\n--- Volumes ---")
            for vol in range(start, end + 1):
                odg = ODG_DIR / f"volume_{vol:02d}.odg"
                if not odg.exists():
                    print(f"  SKIP {odg.name}")
                    fail += 1
                    continue
                if convert_one(odg, PDF_DIR, soffice):
                    ok += 1
                else:
                    fail += 1

    if do_mini:
        if not MINI_DIR.is_dir():
            print(f"SKIP minis: {MINI_DIR} not found")
        else:
            print("\n--- Minis ---")
            for vol in range(start, end + 1):
                odg = MINI_DIR / f"mini_volume_{vol:02d}.odg"
                if not odg.exists():
                    print(f"  SKIP {odg.name}")
                    fail += 1
                    continue
                if convert_one(odg, MINI_PDF_DIR, soffice):
                    ok += 1
                else:
                    fail += 1

    print(f"\nDone. {ok} PDF(s) created, {fail} failed/skipped.")
    if do_vol:
        print(f"  Volumes: {PDF_DIR}/")
    if do_mini:
        print(f"  Minis:   {MINI_PDF_DIR}/")


if __name__ == "__main__":
    main()
