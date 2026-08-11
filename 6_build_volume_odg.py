"""
build_volume_odg.py
-------------------
Builds finished .odg volume files from the master template.

How it works:
  1. First run (or when map is missing): matches the images already
     inside volume_master_template.odg to page_01.png … page_32.png
     from volume_pages/vol_01/ and saves frame_map.json.
  2. For each requested volume: copies the master ZIP entry-by-entry,
     replaces the 32 embedded images with that volume’s pages
     (positions/rotations stay exactly as you set them), and writes
     volume_XX.odg.

IMPORTANT:
  If you edit volume_master_template.odg, DELETE frame_map.json first
  so the mapping is rebuilt.

Usage (Windows):
  py build_volume_odg.py
  → enter 1   or  1-3  or  1-89
"""

import os
import json
import shutil
import hashlib
import zipfile
import tempfile
from pathlib import Path
from lxml import etree

# ============================================================
# Paths – change only if your folders differ
# ============================================================
ROOT = Path(__file__).resolve().parent if "__file__" in dir() else Path.cwd()

MASTER_ODG   = ROOT / "volume_master_template.odg"
VOLUME_PAGES = ROOT / "volume_pages"          # contains vol_01/, vol_02/, …
OUTPUT_DIR   = ROOT / "output_volumes"        # finished .odg files
MAP_FILE     = ROOT / "frame_map.json"        # auto-generated mapping

# ============================================================

NS = {
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
}


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def get_frame_hrefs(content_xml: Path) -> list[str]:
    """Return the 32 Pictures/… hrefs in document order."""
    tree = etree.parse(str(content_xml))
    frames = tree.xpath("//draw:frame[draw:image]", namespaces=NS)
    hrefs = []
    for fr in frames:
        img = fr.find("{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}image")
        if img is not None:
            href = img.get("{http://www.w3.org/1999/xlink}href")
            if href:
                hrefs.append(href)
    return hrefs


def build_map_from_vol01():
    """
    Match each image inside the master to page_XX.png from vol_01
    by MD5. Saves frame_map.json.
    """
    vol01 = VOLUME_PAGES / "vol_01"
    if not vol01.is_dir():
        raise FileNotFoundError(
            f"Need volume_pages/vol_01/ to build the map.\n  Missing: {vol01}"
        )

    page_hashes = {}
    for i in range(1, 33):
        p = vol01 / f"page_{i:02d}.png"
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}")
        page_hashes[md5(p)] = i

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(MASTER_ODG, "r") as z:
            z.extractall(tmp)

        hrefs = get_frame_hrefs(tmp / "content.xml")
        if len(hrefs) != 32:
            raise RuntimeError(f"Expected 32 images in master, found {len(hrefs)}")

        mapping = []
        unmatched = []
        matched_pages = set()
        for i, href in enumerate(hrefs):
            pic = tmp / href
            if not pic.exists():
                raise FileNotFoundError(f"Missing inside master: {href}")
            h = md5(pic)
            page = page_hashes.get(h)
            if page is None:
                unmatched.append((i + 1, href))
            else:
                mapping.append({"href": href, "page": page})
                matched_pages.add(page)

        if unmatched:
            missing_pages = sorted(set(range(1, 33)) - matched_pages)
            print()
            print("Could not match these master images to any page_XX.png:")
            for idx, u in unmatched:
                print(f"  frame #{idx}: {u}")
            print()
            print(f"Matched {len(matched_pages)}/32 pages.")
            print("Page numbers with NO match in the master:")
            print(" ", ", ".join(f"{p:02d}" for p in missing_pages))
            print()
            print("FIX:")
            print("  1. Open volume_master_template.odg in LibreOffice Draw")
            print("  2. For each unmatched frame above, replace that image with the")
            print("     matching file from volume_pages\\vol_01\\")
            print("     (use the missing page numbers listed above)")
            print("  3. Save the master")
            print("  4. Delete frame_map.json if it exists, then re-run this script")
            print()
            print("Those 4 files in the master are older/different versions than")
            print("the current volume_pages/vol_01 pages (covers, templates, or study pages).")
            raise RuntimeError(
                "Mapping failed. Re-insert the missing vol_01 pages into the master."
            )

        if len(mapping) != 32:
            raise RuntimeError(f"Expected 32 mapped frames, got {len(mapping)}")

        with open(MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(mapping, f, indent=2)

        print(f"Saved map → {MAP_FILE}")
        for i, m in enumerate(mapping, 1):
            print(f"  frame {i:2d}  →  page_{m['page']:02d}.png  ({m['href']})")
        return mapping


def load_or_build_map():
    if MAP_FILE.exists():
        with open(MAP_FILE, encoding="utf-8") as f:
            mapping = json.load(f)
        print(f"Loaded existing map: {MAP_FILE}")
        print("  (Delete frame_map.json if you changed the master template)")
        return mapping
    print("No frame_map.json found — building it from vol_01 …")
    return build_map_from_vol01()


def build_one_volume(vol: int, mapping: list):
    src_dir = VOLUME_PAGES / f"vol_{vol:02d}"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Missing ordered pages: {src_dir}")

    for m in mapping:
        p = src_dir / f"page_{m['page']:02d}.png"
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}")

    out_path = OUTPUT_DIR / f"volume_{vol:02d}.odg"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    replacements = {
        m["href"]: (src_dir / f"page_{m['page']:02d}.png")
        for m in mapping
    }

    # Copy master entry-by-entry so empty dirs / package structure stay intact.
    # Only the image bytes for the 32 mapped frames are swapped.
    with zipfile.ZipFile(MASTER_ODG, "r") as zin, \
         zipfile.ZipFile(out_path, "w") as zout:

        # Guarantee mimetype is first and stored uncompressed
        mt_info = zin.getinfo("mimetype")
        mt_data = zin.read("mimetype")
        zout.writestr(mt_info, mt_data, compress_type=zipfile.ZIP_STORED)

        for info in zin.infolist():
            if info.filename == "mimetype":
                continue

            if info.filename in replacements:
                data = replacements[info.filename].read_bytes()
                new_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
                new_info.compress_type = zipfile.ZIP_DEFLATED
                new_info.external_attr = info.external_attr
                zout.writestr(new_info, data)
            else:
                data = zin.read(info.filename) if not info.is_dir() else b""
                zout.writestr(info, data)

    print(f"  Created {out_path}")


def main():
    print("=" * 60)
    print("Kanji Zine – ODG Volume Builder")
    print("=" * 60)

    if not MASTER_ODG.exists():
        print(f"ERROR: Master template not found:\n  {MASTER_ODG}")
        print("Put volume_master_template.odg in the same folder as this script.")
        return

    mapping = load_or_build_map()

    print()
    print("Enter volume number(s):")
    print("  1        → volume_01.odg only")
    print("  1-3      → volumes 01–03")
    print("  1-89     → all")

    user = input("\nVolume(s): ").strip()
    if "-" in user:
        start, end = map(int, user.split("-"))
    else:
        start = end = int(user)

    start = max(1, start)
    end = min(89, end)

    for vol in range(start, end + 1):
        try:
            print(f"\nVolume {vol:02d}")
            build_one_volume(vol, mapping)
        except FileNotFoundError as e:
            print(f"  SKIP: {e}")
        except Exception as e:
            print(f"  ERROR: {e}")
            break

    print(f"\nDone. Finished files are in: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
