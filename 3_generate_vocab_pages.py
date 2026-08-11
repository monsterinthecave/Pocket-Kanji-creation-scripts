"""
generate_vocab_pages.py
-----------------------
Generates flowing vocabulary pages for the Kanji Zine.

TUI style (same as create_kanji_pages.py):
  - Enter a single number or a range, e.g. 1   or   1-6   or   2-22
  - Creates one page per 6 kanji (with 3 examples each)
  - Output goes into output_vocab_pages/

Requires:
  - readingpage.png          (template)
  - kanjidic2.xml
  - JMdict_e (or JMdict_e.xml)
  - NotoSansCJKjp-Bold.otf   (or whatever font is set in config)
  - vocab_config.json
"""

import json
import os
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

# ============================================================
# Load config
# ============================================================
with open("vocab_config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

PATHS = CONFIG["paths"]
LAYOUT = CONFIG["layout"]
SELECTION = CONFIG["selection"]
TEXT_CFG = CONFIG["text"]

TEMPLATE_PATH = PATHS["template"]
OUTPUT_DIR = PATHS["output_dir"]
FONT_PATH = PATHS["font"]
KANJIDIC_PATH = PATHS.get("kanjidic", "kanjidic2.xml")
JMDICT_PATH = PATHS.get("jmdict", "JMdict_e")

START_X = LAYOUT["start_x"]
START_Y = LAYOUT["start_y"]
FONT_SIZE = LAYOUT["font_size"]
MAX_WIDTH = LAYOUT.get("max_width", 700)
LINE_HEIGHT = int(FONT_SIZE * 1.45)   # automatic, no need to set it

EXAMPLES_PER_KANJI = SELECTION["examples_per_kanji"]
MAX_ENGLISH = SELECTION["max_english_chars"]
MAX_COMPOUND_LEN = SELECTION["max_compound_len"]
MIN_ENGLISH_LEN = SELECTION["min_english_len"]

SEPARATOR = TEXT_CFG.get("separator", " • ")
LEADING_DOT = TEXT_CFG.get("leading_dot", True)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# Helpers
# ============================================================

def get_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def load_joyo_list():
    """Ordered list of all Jōyō kanji – same order as create_kanji_pages.py
    (sorted by grade, then stroke count)
    """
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
                joyo.append({
                    "kanji": literal,
                    "grade": grade,
                    "stroke_count": stroke
                })
    # Critical: same sort as the main generator
    joyo.sort(key=lambda x: (x["grade"], x["stroke_count"]))
    return [item["kanji"] for item in joyo]


def get_priority(entry):
    score = 999
    for ke_pri in entry.findall(".//ke_pri"):
        val = ke_pri.text or ""
        if val.startswith("news1"):
            score = min(score, 1)
        elif val.startswith("news2"):
            score = min(score, 2)
        elif val.startswith("nf"):
            try:
                band = int(val[2:])
                score = min(score, 10 + band)
            except ValueError:
                pass
    return score


def is_low_quality(gloss):
    g = gloss.strip().lower()
    if len(g) < MIN_ENGLISH_LEN:
        return True
    if g.endswith("-") or g.endswith("–"):
        return True
    bad = [
        r"^sub-", r"^re-", r"^un-", r"^pre-", r"^anti-",
        r"^non-", r"^co-", r"^ex-", r"^semi-", r"^multi-"
    ]
    return any(re.search(p, g) for p in bad)


def truncate_english(text):
    if len(text) <= MAX_ENGLISH:
        return text
    return text[:MAX_ENGLISH - 1] + "…"


def load_compounds(joyo_set):
    """Return dict: kanji → sorted list of (pri, length, keb, reb, gloss)"""
    print("Loading JMdict (this may take 20–40 seconds)...")
    # Allow both "JMdict_e" and "JMdict_e.xml"
    path = JMDICT_PATH
    if not os.path.exists(path) and os.path.exists(path + ".xml"):
        path = path + ".xml"
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Cannot find {JMDICT_PATH}.\n"
            "Download: http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz\n"
            "Then unzip it into this folder."
        )

    tree = ET.parse(path)
    root = tree.getroot()
    compounds = {k: [] for k in joyo_set}

    for entry in root.findall("entry"):
        kebs = [k.text for k in entry.findall(".//keb") if k.text]
        if not kebs:
            continue

        reb = next((r.text for r in entry.findall(".//reb") if r.text), "")
        if not reb:
            continue

        gloss = ""
        for g in entry.findall(".//gloss"):
            if g.text and (g.get("{http://www.w3.org/XML/1998/namespace}lang") in (None, "eng")):
                gloss = g.text.strip()
                break
        if not gloss or is_low_quality(gloss):
            continue

        pri = get_priority(entry)

        for keb in kebs:
            if len(keb) > MAX_COMPOUND_LEN:
                continue
            for ch in set(keb):
                if ch in compounds:
                    compounds[ch].append((pri, len(keb), keb, reb, gloss))

    # Sort: higher frequency → shorter compound → short English
    for k in compounds:
        compounds[k].sort(key=lambda x: (
            x[0],                                   # frequency
            x[1],                                   # length
            0 if len(x[4]) <= MAX_ENGLISH else 1    # prefer short English
        ))

    print("JMdict loaded.\n")
    return compounds


def normalize_english(text):
    """Normalize English for duplicate detection."""
    t = text.lower().strip()
    if t.endswith("…"):
        t = t[:-1].rstrip()
    # collapse extra spaces
    t = " ".join(t.split())
    return t


def collect_entries(kanji_list, compounds):
    """Collect vocab entries for one page.
    - 3 examples per kanji (or fewer if not enough good ones)
    - Skip compounds whose English meaning is already used on this page
    Returns list of dicts: {head, eng, full}
      head = "漢字(reading)"
      eng  = truncated English
      full = "漢字(reading) english"
    """
    entries = []
    used_english = set()

    for kanji in kanji_list:
        added = 0
        for item in compounds.get(kanji, []):
            if added >= EXAMPLES_PER_KANJI:
                break
            keb, reb, gloss = item[2], item[3], item[4]
            eng = truncate_english(gloss)
            key = normalize_english(eng)

            if key in used_english:
                continue

            used_english.add(key)
            head = f"{keb}({reb})"
            entries.append({
                "head": head,
                "eng": eng,
                "full": f"{head} {eng}",
            })
            added += 1

    return entries


def text_width(text, font):
    """Return the rendered width of text in pixels (real font metrics)."""
    try:
        return font.getlength(text)
    except AttributeError:
        bbox = font.getbbox(text)
        return bbox[2] - bbox[0]


def layout_entries(entries, font, max_width):
    """
    Pack entries into lines using real pixel widths.

    Returns list of (text, align) where align is "left" or "right".
    English-only overflow lines are right-aligned; everything else left.

    Rules:
    1. Prefer keeping 漢字(reading) english on one line, joined with " • ".
    2. If the full entry does not fit on the current line, start a new line.
    3. If even on a fresh line the full entry is wider than max_width,
       put head on its own line and English on the next (right-justified,
       no leading •).
    """
    lines = []  # list of (text, align)
    current = ""

    def flush():
        nonlocal current
        if current:
            lines.append((current, "left"))
            current = ""

    for e in entries:
        head, eng, full = e["head"], e["eng"], e["full"]

        if current:
            candidate = current + SEPARATOR + full
        else:
            candidate = ("• " + full) if LEADING_DOT else full

        if text_width(candidate, font) <= max_width:
            current = candidate
            continue

        flush()

        alone = ("• " + full) if LEADING_DOT else full
        if text_width(alone, font) <= max_width:
            current = alone
            continue

        # Split: head left, English right-justified on next line(s)
        head_line = ("• " + head) if LEADING_DOT else head
        lines.append((head_line, "left"))

        if eng:
            if text_width(eng, font) <= max_width:
                lines.append((eng, "right"))
            else:
                words = eng.split()
                buf = ""
                for w in words:
                    test = (buf + " " + w).strip()
                    if text_width(test, font) <= max_width or not buf:
                        buf = test
                    else:
                        lines.append((buf, "right"))
                        buf = w
                if buf:
                    lines.append((buf, "right"))
        current = ""

    flush()
    return lines


def create_page(kanji_list, compounds, vol_label, page_in_vol):
    """Render one vocabulary page and save it"""
    img = Image.open(TEMPLATE_PATH).convert("RGBA")
    draw = ImageDraw.Draw(img)
    font = get_font(FONT_SIZE)

    entries = collect_entries(kanji_list, compounds)
    lines = layout_entries(entries, font, MAX_WIDTH)

    y = START_Y
    right_edge = START_X + MAX_WIDTH
    for text, align in lines:
        if align == "right":
            # Right-justify within the text box
            try:
                draw.text((right_edge, y), text, font=font, fill="black", anchor="ra")
            except TypeError:
                # Older Pillow without anchor
                tw = text_width(text, font)
                draw.text((right_edge - tw, y), text, font=font, fill="black")
        else:
            draw.text((START_X, y), text, font=font, fill="black")
        y += LINE_HEIGHT

    vol_num = vol_label.replace("vol", "") if vol_label.startswith("vol") else vol_label
    filename = os.path.join(OUTPUT_DIR, f"vocab_vol{int(vol_num):02d}_p{page_in_vol+1}.png")
    img.save(filename)
    print(f"Created: {filename}  ({len(entries)} entries, {len(lines)} lines)")
    return filename


def main():
    print("=" * 60)
    print("Kanji Zine – Vocabulary Page Generator")
    print("=" * 60)

    if not os.path.exists(TEMPLATE_PATH):
        print(f"ERROR: Template not found: {TEMPLATE_PATH}")
        return

    joyo = load_joyo_list()
    total = len(joyo)
    num_volumes = (total + 23) // 24          # 24 kanji per volume → 89 volumes
    print(f"Total Jōyō kanji : {total}")
    print(f"Volumes          : {num_volumes}  (24 kanji each)")
    print()
    print("Enter volume number(s):")
    print("  1        → Volume 1 only (4 pages)")
    print("  5        → Volume 5 only")
    print("  1-3      → Volumes 1, 2 and 3")
    print("  1-89     → all volumes")

    compounds = load_compounds(set(joyo))

    user_input = input("\nVolume(s): ").strip()

    if "-" in user_input:
        v_start, v_end = map(int, user_input.split("-"))
    else:
        v_start = v_end = int(user_input)

    # Clamp to valid volumes
    v_start = max(1, v_start)
    v_end = min(num_volumes, v_end)

    if v_start > v_end:
        print("Invalid range.")
        return

    total_pages = 0
    for vol in range(v_start, v_end + 1):
        # Volume N covers kanji (N-1)*24 + 1  to  N*24
        k_start = (vol - 1) * 24 + 1
        k_end = min(vol * 24, total)
        print(f"\n--- Volume {vol}  (kanji {k_start}–{k_end}) ---")

        # 4 pages of 6 kanji each
        for page_in_vol in range(4):
            i = k_start - 1 + page_in_vol * 6
            chunk = joyo[i : i + 6]
            if not chunk:
                break
            create_page(chunk, compounds, f"vol{vol}", page_in_vol)
            total_pages += 1

    print(f"\nDone. {total_pages} page(s) written to: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
