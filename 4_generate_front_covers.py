"""
generate_front_covers.py
------------------------
Stamps volume number (1–89) and the 24 kanji for that volume
onto fronttemplate.png.

TUI:
  1        → Volume 1 only
  5        → Volume 5 only
  1-3      → Volumes 1, 2, 3
  1-89     → all volumes

Uses the same Jōyō order as create_kanji_pages.py and generate_vocab_pages.py
(sorted by grade, then stroke count).
"""

import json
import os
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

# ============================================================
# Config
# ============================================================
with open("front_config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

PATHS = CONFIG["paths"]
VOL_NUM = CONFIG["volume_number"]
KANJI_AREA = CONFIG["kanji_area"]

TEMPLATE_PATH = PATHS["template"]
OUTPUT_DIR = PATHS["output_dir"]
FONT_PATH = PATHS["font"]
KANJIDIC_PATH = PATHS.get("kanjidic", "kanjidic2.xml")

KANJI_PER_VOLUME = 24

os.makedirs(OUTPUT_DIR, exist_ok=True)


def get_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def load_joyo_list():
    """Same order as the main generator: grade → stroke count."""
    tree = ET.parse(KANJIDIC_PATH)
    root = tree.getroot()
    joyo = []
    for char in root.findall(".//character"):
        grade_elem = char.find(".//grade")
        if grade_elem is not None:
            grade = int(grade_elem.text)
            if 1 <= grade <= 8:
                literal = char.find("literal").text
                stroke_elem = char.find(".//stroke_count")
                stroke = int(stroke_elem.text) if stroke_elem is not None else 0
                joyo.append({"kanji": literal, "grade": grade, "stroke": stroke})
    joyo.sort(key=lambda x: (x["grade"], x["stroke"]))
    return [item["kanji"] for item in joyo]


def create_front_cover(vol, joyo):
    """Render one front cover for the given volume number (1-based)."""
    total = len(joyo)
    k_start = (vol - 1) * KANJI_PER_VOLUME
    k_end = min(vol * KANJI_PER_VOLUME, total)
    kanji_list = joyo[k_start:k_end]

    if not kanji_list:
        print(f"  Volume {vol}: no kanji, skipped")
        return None

    img = Image.open(TEMPLATE_PATH).convert("RGBA")
    draw = ImageDraw.Draw(img)

    # ----- Volume number (always 2 digits: 01, 02, ... 89) -----
    num_font = get_font(VOL_NUM["font_size"])
    num_text = f"{vol:02d}"
    # Center the number on the given point (anchor mm = middle of text)
    # Pillow >= 8 supports anchor; fall back if needed
    try:
        draw.text(
            (VOL_NUM["x"], VOL_NUM["y"]),
            num_text,
            font=num_font,
            fill="black",
            anchor=VOL_NUM.get("anchor", "mm"),
        )
    except TypeError:
        # Older Pillow: manually center
        bbox = num_font.getbbox(num_text)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            (VOL_NUM["x"] - tw // 2, VOL_NUM["y"] - th // 2),
            num_text,
            font=num_font,
            fill="black",
        )

    # ----- 24 kanji grid -----
    x1, y1 = KANJI_AREA["x1"], KANJI_AREA["y1"]
    x2, y2 = KANJI_AREA["x2"], KANJI_AREA["y2"]
    cols = KANJI_AREA.get("cols", 6)
    rows = KANJI_AREA.get("rows", 4)
    kfont = get_font(KANJI_AREA["font_size"])

    cell_w = (x2 - x1) / cols
    cell_h = (y2 - y1) / rows

    for i, kanji in enumerate(kanji_list):
        if i >= cols * rows:
            break
        col = i % cols
        row = i // cols
        cx = x1 + cell_w * col + cell_w / 2
        cy = y1 + cell_h * row + cell_h / 2
        try:
            draw.text((cx, cy), kanji, font=kfont, fill="black", anchor="mm")
        except TypeError:
            bbox = kfont.getbbox(kanji)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cx - tw // 2, cy - th // 2), kanji, font=kfont, fill="black")

    filename = os.path.join(OUTPUT_DIR, f"front_vol{vol:02d}.png")
    img.save(filename)
    print(f"Created: {filename}  (kanji {k_start+1}–{k_end}: {''.join(kanji_list)})")
    return filename


def main():
    print("=" * 60)
    print("Kanji Zine – Front Cover Generator")
    print("=" * 60)

    if not os.path.exists(TEMPLATE_PATH):
        print(f"ERROR: Template not found: {TEMPLATE_PATH}")
        return

    joyo = load_joyo_list()
    total = len(joyo)
    num_volumes = (total + KANJI_PER_VOLUME - 1) // KANJI_PER_VOLUME
    print(f"Total Jōyō kanji : {total}")
    print(f"Volumes          : {num_volumes}")
    print()
    print("Enter volume number(s):")
    print("  1        → Volume 1 only")
    print("  1-3      → Volumes 1, 2 and 3")
    print("  1-89     → all volumes")

    user_input = input("\nVolume(s): ").strip()
    if "-" in user_input:
        v_start, v_end = map(int, user_input.split("-"))
    else:
        v_start = v_end = int(user_input)

    v_start = max(1, v_start)
    v_end = min(num_volumes, v_end)
    if v_start > v_end:
        print("Invalid range.")
        return

    for vol in range(v_start, v_end + 1):
        create_front_cover(vol, joyo)

    print(f"\nDone. Covers written to: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
