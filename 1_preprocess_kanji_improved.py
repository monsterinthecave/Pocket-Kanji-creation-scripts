import os
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
from svg.path import parse_path

KANJI_SVG_FOLDER = "kanji"
OUTPUT_FOLDER = "stroke_images"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

BG_COLOR = (255, 255, 255, 255)
PADDING = 5          # Slightly tighter than before
START_MARKER_RADIUS = 5.5   # Visible but not overpowering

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
                joyo.append({
                    "kanji": literal,
                    "grade": grade,
                    "stroke_count": stroke
                })

    joyo.sort(key=lambda x: (x["grade"], x["stroke_count"]))
    return joyo

def get_svg_path(kanji):
    codepoint = ord(kanji)
    return os.path.join(KANJI_SVG_FOLDER, f"{codepoint:05x}.svg")

def get_global_bounds(stroke_paths):
    all_points = []
    for d_string in stroke_paths:
        try:
            path = parse_path(d_string)
            for segment in path:
                for t in [i / 30 for i in range(31)]:
                    point = segment.point(t)
                    all_points.append((point.real, point.imag))
        except:
            continue

    if not all_points:
        return 0, 0, 100, 100

    return (
        min(p[0] for p in all_points),
        min(p[1] for p in all_points),
        max(p[0] for p in all_points),
        max(p[1] for p in all_points)
    )

def render_cumulative_strokes(stroke_paths, up_to_index, global_bounds, size):
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    min_x, min_y, max_x, max_y = global_bounds
    stroke_w = max_x - min_x
    stroke_h = max_y - min_y

    if stroke_w == 0 or stroke_h == 0:
        return img

    scale = min((size * 0.85) / stroke_w, (size * 0.85) / stroke_h)
    offset_x = (size - stroke_w * scale) / 2
    offset_y = (size - stroke_h * scale) / 2

    for i in range(up_to_index + 1):
        d_string = stroke_paths[i]
        try:
            path = parse_path(d_string)
            points = []
            for segment in path:
                for t in [j / 25 for j in range(26)]:
                    point = segment.point(t)
                    points.append((point.real, point.imag))

            if len(points) > 1:
                scaled = [(offset_x + (p[0] - min_x) * scale,
                           offset_y + (p[1] - min_y) * scale) for p in points]

                # Draw the stroke line
                line_width = 4.5
                draw.line(scaled, fill="black", width=int(line_width))

                # === B: Stroke start marker (only on the newest stroke) ===
                if i == up_to_index:
                    start_x, start_y = scaled[0]
                    r = START_MARKER_RADIUS
                    draw.ellipse(
                        [start_x - r, start_y - r, start_x + r, start_y + r],
                        fill="black"
                    )
        except:
            continue

    return img

def get_adaptive_grid_settings(num_strokes):
    """
    Improved dynamic layout:
    - Simple kanji (few strokes) → fewer columns + larger cells → much better space usage
    - Complex kanji → more columns as before
    """
    if num_strokes <= 4:
        return 3, 195          # Very simple kanji: big cells, minimal empty space
    elif num_strokes <= 8:
        return 4, 175
    elif num_strokes <= 12:
        return 5, 155
    elif num_strokes <= 18:
        return 6, 140
    elif num_strokes <= 24:
        return 7, 125
    else:
        return 8, 112          # Very complex (like 鬱)

def create_progressive_grid(kanji, stroke_paths):
    num_strokes = len(stroke_paths)
    if num_strokes == 0:
        return None

    cols, cell_size = get_adaptive_grid_settings(num_strokes)
    global_bounds = get_global_bounds(stroke_paths)

    rows = (num_strokes + cols - 1) // cols

    grid_w = cols * cell_size + (cols + 1) * PADDING
    grid_h = rows * cell_size + (rows + 1) * PADDING

    img = Image.new("RGBA", (grid_w, grid_h), BG_COLOR)

    for stage in range(num_strokes):
        row = stage // cols
        col = stage % cols

        x = PADDING + col * (cell_size + PADDING)
        y = PADDING + row * (cell_size + PADDING)

        stage_img = render_cumulative_strokes(stroke_paths, stage, global_bounds, size=cell_size - 10)
        if stage_img:
            img.paste(stage_img, (x + 5, y + 5), stage_img)

    return img

def main():
    joyo = load_joyo_kanji()
    print(f"Generating progressive stroke images for {len(joyo)} kanji...")

    for index, entry in enumerate(joyo, 1):
        kanji = entry["kanji"]
        svg_file = get_svg_path(kanji)

        if not os.path.exists(svg_file):
            print(f"[{index:04d}] Skipped (no SVG): {kanji}")
            continue

        try:
            tree = ET.parse(svg_file)
            root = tree.getroot()
            paths = [p.get("d") for p in root.findall(".//{http://www.w3.org/2000/svg}path") if p.get("d")]
        except:
            print(f"[{index:04d}] Error parsing: {kanji}")
            continue

        grid_img = create_progressive_grid(kanji, paths)

        if grid_img:
            filename = f"study_{index:04d}.png"
            filepath = os.path.join(OUTPUT_FOLDER, filename)
            grid_img.save(filepath)
            print(f"[{index:04d}] Saved: {filename} ({kanji}) - {len(paths)} stages")
        else:
            print(f"[{index:04d}] Failed: {kanji}")

    print("\nDone! Progressive stroke images saved in 'stroke_images/' folder.")

if __name__ == "__main__":
    main()