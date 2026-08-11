"""
assemble_volume_pages.py
------------------------
Fully automated gather + order of the 32 pages for any volume.

For each requested volume it creates:
  volume_pages/vol_XX/
    page_01.png  ← front cover
    page_02.png  ← firsttemplate.png
    page_03.png … page_26.png  ← 24 study pages
    page_27.png … page_30.png  ← 4 vocab pages
    page_31.png  ← backtemplate.png
    page_32.png  ← backcover.png

No manual file moving. Run on Windows with:
  py assemble_volume_pages.py
"""

import os
import shutil
import xml.etree.ElementTree as ET

# ============================================================
# Paths – adjust only if your folder names differ
# ============================================================
ROOT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()

KANJI_DIR   = os.path.join(ROOT, "output_kanji_pages")
VOCAB_DIR   = os.path.join(ROOT, "output_vocab_pages")
FRONT_DIR   = os.path.join(ROOT, "output_front_covers")
OUTPUT_ROOT = os.path.join(ROOT, "volume_pages")

FIRST_PAGE  = os.path.join(ROOT, "firsttemplate.png")
LAST_PAGE   = os.path.join(ROOT, "backtemplate.png")
BACK_COVER  = os.path.join(ROOT, "backcover.png")
KANJIDIC    = os.path.join(ROOT, "kanjidic2.xml")

KANJI_PER_VOLUME = 24


def load_joyo_count():
    """Return total number of Jōyō kanji (for volume bounds)."""
    if not os.path.exists(KANJIDIC):
        # Fallback if kanjidic is not present – assume 2136
        return 2136
    tree = ET.parse(KANJIDIC)
    root = tree.getroot()
    count = 0
    for char in root.findall(".//character"):
        grade = char.find(".//grade")
        if grade is not None and 1 <= int(grade.text) <= 8:
            count += 1
    return count


def study_path(n: int) -> str:
    """study_0001.png style"""
    return os.path.join(KANJI_DIR, f"study_{n:04d}.png")


def front_path(vol: int) -> str:
    return os.path.join(FRONT_DIR, f"front_vol{vol:02d}.png")


def vocab_path(vol: int, page: int) -> str:
    """vocab_vol01_p1.png … p4.png"""
    return os.path.join(VOCAB_DIR, f"vocab_vol{vol:02d}_p{page}.png")


def safe_copy(src: str, dst: str, label: str):
    if not os.path.exists(src):
        raise FileNotFoundError(f"Missing {label}:\n  {src}")
    shutil.copy2(src, dst)
    print(f"  {os.path.basename(dst)}  ←  {os.path.basename(src)}")


def assemble_volume(vol: int, total_kanji: int):
    k_start = (vol - 1) * KANJI_PER_VOLUME + 1
    k_end = min(vol * KANJI_PER_VOLUME, total_kanji)

    out_dir = os.path.join(OUTPUT_ROOT, f"vol_{vol:02d}")
    os.makedirs(out_dir, exist_ok=True)

    print(f"\n=== Volume {vol:02d}  (kanji {k_start}–{k_end}) ===")
    print(f"Output: {out_dir}")

    # 01 – Front cover
    safe_copy(front_path(vol), os.path.join(out_dir, "page_01.png"), "front cover")

    # 02 – First page (static)
    safe_copy(FIRST_PAGE, os.path.join(out_dir, "page_02.png"), "firsttemplate.png")

    # 03–26 – 24 kanji study pages
    page_num = 3
    for k in range(k_start, k_end + 1):
        safe_copy(study_path(k), os.path.join(out_dir, f"page_{page_num:02d}.png"), f"study_{k:04d}")
        page_num += 1

    # If a volume has fewer than 24 kanji (last volume), pad? 
    # For now we only go as far as real kanji exist.
    # Pages 27–30 still expected to exist.

    # 27–30 – 4 vocabulary pages
    for p in range(1, 5):
        safe_copy(vocab_path(vol, p), os.path.join(out_dir, f"page_{26+p:02d}.png"), f"vocab p{p}")

    # 31 – Outro / last page (static)
    safe_copy(LAST_PAGE, os.path.join(out_dir, "page_31.png"), "backtemplate.png")

    # 32 – Back cover (static)
    safe_copy(BACK_COVER, os.path.join(out_dir, "page_32.png"), "backcover.png")

    expected = 2 + (k_end - k_start + 1) + 4 + 2   # front+first + study + vocab + last+back
    actual = len([f for f in os.listdir(out_dir) if f.startswith("page_")])
    print(f"  → {actual} page images ready")


def main():
    print("=" * 60)
    print("Kanji Zine – Volume Page Assembler")
    print("=" * 60)

    total_kanji = load_joyo_count()
    num_volumes = (total_kanji + KANJI_PER_VOLUME - 1) // KANJI_PER_VOLUME
    print(f"Total Jōyō kanji : {total_kanji}")
    print(f"Volumes          : {num_volumes}")
    print()
    print("This script only gathers & orders the 32 images.")
    print("It does NOT build the .odg yet.")
    print()
    print("Examples:")
    print("  1        → Volume 01 only")
    print("  1-3      → Volumes 01–03")
    print("  1-89     → all volumes")

    user = input("\nVolume(s): ").strip()
    if "-" in user:
        v_start, v_end = map(int, user.split("-"))
    else:
        v_start = v_end = int(user)

    v_start = max(1, v_start)
    v_end = min(num_volumes, v_end)

    # Quick existence checks for the static files
    for label, path in [
        ("firsttemplate.png", FIRST_PAGE),
        ("backtemplate.png", LAST_PAGE),
        ("backcover.png", BACK_COVER),
    ]:
        if not os.path.exists(path):
            print(f"\nWARNING: {label} not found at:\n  {path}")
            print("The script will fail when it reaches that file.")

    for vol in range(v_start, v_end + 1):
        try:
            assemble_volume(vol, total_kanji)
        except FileNotFoundError as e:
            print(f"\nERROR on volume {vol}:")
            print(e)
            print("Skipping remaining volumes.")
            break

    print(f"\nDone. Ordered pages are in: {OUTPUT_ROOT}/")


if __name__ == "__main__":
    main()
