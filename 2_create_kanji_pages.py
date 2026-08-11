import json
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import os

# ============================================
# CURATED RADICAL MAPPING
# ============================================
# Clean, maintainable mapping of radical number → character.
# This is the recommended way. Edit here if anything looks wrong.

RADICAL_CHAR = {
    1: "一", 2: "丨", 3: "丶", 4: "丿", 5: "乙", 6: "亅",
    7: "二", 8: "亠", 9: "人", 10: "儿", 11: "入", 12: "八",
    13: "冂", 14: "冖", 15: "冫", 16: "几", 17: "凵", 18: "刀",
    19: "力", 20: "勹", 21: "匕", 22: "匚", 23: "匸", 24: "十",
    25: "卜", 26: "卩", 27: "厂", 28: "厶", 29: "又", 30: "口",
    31: "囗", 32: "土", 33: "士", 34: "夂", 35: "夊", 36: "夕",
    37: "大", 38: "女", 39: "子", 40: "宀", 41: "寸", 42: "小",
    43: "尢", 44: "尸", 45: "屮", 46: "山", 47: "川", 48: "工",
    49: "己", 50: "巾", 51: "干", 52: "幺", 53: "广", 54: "廴",
    55: "廾", 56: "弋", 57: "弓", 58: "彐", 59: "彡", 60: "彳",
    61: "心", 62: "戈", 63: "戶", 64: "手", 65: "支", 66: "攴",
    67: "文", 68: "斗", 69: "斤", 70: "方", 71: "无", 72: "日",
    73: "曰", 74: "月", 75: "木", 76: "欠", 77: "止", 78: "歹",
    79: "殳", 80: "毋", 81: "比", 82: "毛", 83: "氏", 84: "气",
    85: "水", 86: "火", 87: "爪", 88: "父", 89: "爻", 90: "爿",
    91: "片", 92: "牙", 93: "牛", 94: "犬", 95: "玄", 96: "王",  # corrected for 王, 五, etc.
    97: "瓜", 98: "瓦", 99: "甘", 100: "生", 101: "用", 102: "田",
    103: "疋", 104: "疒", 105: "癶", 106: "白", 107: "皮", 108: "皿",
    109: "目", 110: "矛", 111: "矢", 112: "石", 113: "示", 114: "禸",
    115: "禾", 116: "穴", 117: "立", 118: "竹", 119: "米", 120: "糸",
    121: "缶", 122: "网", 123: "羊", 124: "羽", 125: "老", 126: "而",
    127: "耒", 128: "耳", 129: "聿", 130: "肉", 131: "臣", 132: "自",
    133: "至", 134: "臼", 135: "舌", 136: "舛", 137: "舟", 138: "艮",
    139: "色", 140: "艸", 141: "虍", 142: "虫", 143: "血", 144: "行",
    145: "衣", 146: "西", 147: "見", 148: "角", 149: "言", 150: "谷",
    151: "豆", 152: "豕", 153: "豸", 154: "貝", 155: "赤", 156: "走",
    157: "足", 158: "身", 159: "車", 160: "辛", 161: "辰", 162: "辵",
    163: "邑", 164: "酉", 165: "釆", 166: "里", 167: "金", 168: "長",
    169: "門", 170: "阜", 171: "隶", 172: "隹", 173: "雨", 174: "靑",
    175: "非", 176: "面", 177: "革", 178: "韋", 179: "韭", 180: "音",
    181: "頁", 182: "風", 183: "飛", 184: "食", 185: "首", 186: "香",
    187: "馬", 188: "骨", 189: "高", 190: "髟", 191: "鬥", 192: "鬯",
    193: "鬲", 194: "鬼", 195: "魚", 196: "鳥", 197: "鹵", 198: "鹿",
    199: "麥", 200: "麻", 201: "黃", 202: "黍", 203: "黑", 204: "黹",
    205: "黽", 206: "鼎", 207: "鼓", 208: "鼠", 209: "鼻", 210: "齊",
    211: "齒", 212: "龍", 213: "龜", 214: "龠"
}

# === Config and paths ===
with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TEMPLATE_PATH = CONFIG["paths"]["template"]
OUTPUT_DIR = CONFIG["paths"]["output_dir"]
STROKE_IMAGES_FOLDER = CONFIG["paths"]["stroke_images_folder"]
FONT_PATH = CONFIG["paths"]["font"]
FONT_SIZES = CONFIG["font_sizes"]
SECTIONS = CONFIG["sections"]
STROKE_AREA = CONFIG["stroke_area"]
TEXT_RULES = CONFIG.get("text_rules", {})

os.makedirs(OUTPUT_DIR, exist_ok=True)
LOGS_DIR = os.path.join(OUTPUT_DIR, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

# This will be set at the start of each run
RUN_LOG_PATH = None

def load_joyo_kanji():
    tree = ET.parse("kanjidic2.xml")
    root = tree.getroot()
    joyo = []
    for char in root.findall(".//character"):
        grade_elem = char.find(".//grade")
        if grade_elem is not None:
            grade = int(grade_elem.text)
            if 1 <= grade <= 8:
                literal = char.find("literal").text
                stroke = int(char.find(".//stroke_count").text)
                onyomi = [r.text for r in char.findall(".//reading[@r_type='ja_on']")]
                kunyomi = [r.text for r in char.findall(".//reading[@r_type='ja_kun']")]
                meanings = [m.text for m in char.findall(".//meaning") if m.get("m_lang", "en") == "en"]
                rad_elem = char.find(".//rad_value[@rad_type='classical']")
                radical_num = int(rad_elem.text) if rad_elem is not None else 0
                radical_char = RADICAL_CHAR.get(radical_num, str(radical_num))
                joyo.append({
                    "kanji": literal,
                    "grade": grade,
                    "stroke_count": stroke,
                    "onyomi": onyomi,
                    "kunyomi": kunyomi,
                    "english": meanings,
                    "radical_num": radical_num,
                    "radical_char": radical_char
                })
    joyo.sort(key=lambda x: (x["grade"], x["stroke_count"]))
    return joyo

JOYO_KANJI = load_joyo_kanji()

def verify_radicals(sample_count=20):
    """Quick check of radical characters"""
    print(f"\n=== Radical Verification (first {sample_count} kanji) ===")
    for i in range(min(sample_count, len(JOYO_KANJI))):
        k = JOYO_KANJI[i]
        print(f"{k['kanji']} (study {i+1:04d}) → Radical {k['radical_num']} = {k['radical_char']}")
    print("=== End verification ===\n")

def format_readings(readings, max_readings=None):
    """Format readings. KANJIDIC2 uses '.' for okurigana (e.g. こ.る).
    Limits to max_readings items. No hard character limit."""
    if not readings:
        return ""
    if max_readings is None:
        max_readings = 3
    cleaned = list(readings)
    text = "、".join(cleaned[:max_readings])
    if len(cleaned) > max_readings:
        text += "…"
    return text

def format_english(meanings, max_defs=None, max_chars=None):
    """Format English meanings. Uses values from TEXT_RULES when available."""
    if not meanings:
        return ""
    if max_defs is None:
        max_defs = TEXT_RULES.get("english_max_defs", 2)
    if max_chars is None:
        max_chars = TEXT_RULES.get("english_max_chars", 30)
    text = " / ".join(meanings[:max_defs])
    if len(text) > max_chars:
        text = text[:max_chars-1] + "…"
    return text

def get_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except:
        return ImageFont.load_default()

def create_page(kanji_data, study_number):
    img = Image.open(TEMPLATE_PATH).convert("RGBA")
    draw = ImageDraw.Draw(img)

    # Load fonts from the new per-section font_sizes
    font_kanji   = get_font(FONT_SIZES.get("kanji", 120))
    font_onyomi  = get_font(FONT_SIZES.get("onyomi", 28))
    font_kunyomi = get_font(FONT_SIZES.get("kunyomi", 28))
    font_english = get_font(FONT_SIZES.get("english", 22))
    font_jouyou  = get_font(FONT_SIZES.get("jouyou", 28))
    font_radical = get_font(FONT_SIZES.get("radical", 16))

    # Prepare the exact strings that will be drawn
    text_kanji   = kanji_data["kanji"]
    text_onyomi  = format_readings(kanji_data["onyomi"], TEXT_RULES.get("onyomi_max_readings", 3))
    text_kunyomi = format_readings(kanji_data["kunyomi"], TEXT_RULES.get("kunyomi_max_readings", 3))
    text_english = format_english(kanji_data["english"])
    text_jouyou  = f"G{kanji_data['grade']}・S{kanji_data['stroke_count']}"
    rad_char     = kanji_data.get("radical_char", "")

    # Draw everything
    draw.text((SECTIONS["kanji"]["x"], SECTIONS["kanji"]["y"]), text_kanji, font=font_kanji, fill="black")
    draw.text((SECTIONS["onyomi"]["x"], SECTIONS["onyomi"]["y"]), text_onyomi, font=font_onyomi, fill="black")

    # Kunyomi: optionally split into two lines after the first 、
    kun_x = SECTIONS["kunyomi"]["x"]
    kun_y = SECTIONS["kunyomi"]["y"]
    if TEXT_RULES.get("kunyomi_two_lines", False) and "、" in text_kunyomi:
        first, rest = text_kunyomi.split("、", 1)
        first_line = first + "、"
        second_line = rest
        draw.text((kun_x, kun_y), first_line, font=font_kunyomi, fill="black")
        gap = TEXT_RULES.get("kunyomi_line_gap", 28)
        draw.text((kun_x, kun_y + gap), second_line, font=font_kunyomi, fill="black")
        # for the log, keep the single-line version
    else:
        draw.text((kun_x, kun_y), text_kunyomi, font=font_kunyomi, fill="black")

    draw.text((SECTIONS["english"]["x"], SECTIONS["english"]["y"]), text_english, font=font_english, fill="black")
    draw.text((SECTIONS["jouyou"]["x"], SECTIONS["jouyou"]["y"]), text_jouyou, font=font_jouyou, fill="black")

    # Radical character inside the 部首 circle
    if rad_char:
        draw.text((SECTIONS["radical"]["x"], SECTIONS["radical"]["y"]),
                  rad_char, font=font_radical, fill="black")

    # === Append to the single run log ===
    if RUN_LOG_PATH:
        with open(RUN_LOG_PATH, "a", encoding="utf-8") as logf:
            logf.write(f"\n--- study_{study_number:04d}  {text_kanji} ---\n")
            logf.write(f"Grade: {kanji_data['grade']}   Strokes: {kanji_data['stroke_count']}   Radical: {rad_char} ({kanji_data.get('radical_num', 0)})\n")
            logf.write(f"onyomi:   '{text_onyomi}'   (len={len(text_onyomi)})\n")
            logf.write(f"kunyomi:  '{text_kunyomi}'   (len={len(text_kunyomi)})\n")
            logf.write(f"english:  '{text_english}'   (len={len(text_english)})\n")
            logf.write(f"jouyou:   '{text_jouyou}'\n")
            logf.write(f"raw_kunyomi: {kanji_data['kunyomi']}\n")

    # Section 5 - Progressive Stroke Grid
    # Improved scaling: fit with safety margin, no artificial max cap
    if STROKE_AREA.get("enabled", True):
        stroke_img_path = os.path.join(STROKE_IMAGES_FOLDER, f"study_{study_number:04d}.png")
        if os.path.exists(stroke_img_path):
            stroke_img = Image.open(stroke_img_path).convert("RGBA")
            x1, y1, x2, y2 = STROKE_AREA["x1"], STROKE_AREA["y1"], STROKE_AREA["x2"], STROKE_AREA["y2"]
            avail_w = x2 - x1
            avail_h = y2 - y1
            img_w, img_h = stroke_img.size

            if img_w > 0 and img_h > 0:
                # Calculate best fit scale (contain), then apply small safety margin
                scale_w = avail_w / img_w
                scale_h = avail_h / img_h
                scale = min(scale_w, scale_h) * 0.97   # 3% safety margin to prevent edge clipping

                new_w = max(1, int(img_w * scale))
                new_h = max(1, int(img_h * scale))

                stroke_img = stroke_img.resize((new_w, new_h), Image.LANCZOS)

                paste_x = x1 + (avail_w - new_w) // 2
                paste_y = y1 + (avail_h - new_h) // 2
                img.paste(stroke_img, (paste_x, paste_y), stroke_img)
        else:
            print(f"Warning: Missing stroke image for study_{study_number:04d}")

    filename = f"{OUTPUT_DIR}/study_{study_number:04d}.png"
    img.save(filename)
    print(f"Created: {filename}")

def main():
    global RUN_LOG_PATH
    from datetime import datetime

    print(f"Total Jōyō kanji loaded: {len(JOYO_KANJI)}")
    
    # Create ONE log file for this entire run
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    RUN_LOG_PATH = os.path.join(LOGS_DIR, f"run_{timestamp}.txt")
    
    with open(RUN_LOG_PATH, "w", encoding="utf-8") as logf:
        logf.write(f"=== Kanji Zine Run Log ===\n")
        logf.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        logf.write(f"Total Jōyō kanji available: {len(JOYO_KANJI)}\n")
        logf.write("=" * 60 + "\n")
    
    print(f"Run log will be saved to: {RUN_LOG_PATH}")
    
    user_input = input("Enter kanji numbers (e.g. 1-20 or 5): ").strip()
    if "-" in user_input:
        start, end = map(int, user_input.split("-"))
        numbers = range(start, end + 1)
    else:
        numbers = [int(user_input)]
    
    for num in numbers:
        if 1 <= num <= len(JOYO_KANJI):
            create_page(JOYO_KANJI[num - 1], num)
        else:
            print(f"Number {num} out of range (1-{len(JOYO_KANJI)})")
    
    with open(RUN_LOG_PATH, "a", encoding="utf-8") as logf:
        logf.write("\n" + "=" * 60 + "\n")
        logf.write(f"Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    print(f"\nDone. Full run log saved to:\n{RUN_LOG_PATH}")

if __name__ == "__main__":
    main()
