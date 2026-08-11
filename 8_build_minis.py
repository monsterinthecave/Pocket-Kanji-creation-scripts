"""
build_minis.py
--------------
Builds "mini" ODG files from the full volume PDFs.

Each mini is letter-size with a 2x2 grid of 4" x 5.25" images.
There are 4 pages in the mini (one per sheet of the original volume).
On each mini page the same sheet is placed in all 4 quadrants so that
when you cut, you get 4 identical mini copies of that sheet.

Sheet images are auto-cropped to remove PDF page margin whitespace
(matching LibreOffice File | Export behaviour).

Requires:
  - output_pdfs/volume_XX.pdf  (from odg_to_pdf.py)
  - py -m pip install pymupdf lxml Pillow

Usage:
  py build_minis.py
  -> enter 1  or  1-3  or  1-89
"""

import os
import zipfile
import tempfile
from pathlib import Path

try:
    import fitz  # pymupdf
except ImportError:
    fitz = None

try:
    from PIL import Image
except ImportError:
    Image = None

from lxml import etree

ROOT = Path(__file__).resolve().parent if "__file__" in dir() else Path.cwd()
PDF_DIR = ROOT / "output_pdfs"
MINI_DIR = ROOT / "output_minis"

# 4" x 5.25" in cm (matches your example)
CELL_W = "10.16cm"
CELL_H = "13.335cm"
MARGIN = 0.635  # cm

QUADRANTS = [
    (MARGIN, MARGIN),
    (MARGIN + 10.16, MARGIN),
    (MARGIN, MARGIN + 13.335),
    (MARGIN + 10.16, MARGIN + 13.335),
]

PAGE_W = "21.59cm"
PAGE_H = "27.94cm"


def trim_whitespace(png_path: Path, threshold: int = 250) -> Path:
    """
    Crop near-white margins from a rendered PDF page so the content
    fills the image edge-to-edge (like LibreOffice File | Export).
    Always writes a trimmed file and returns its path.
    """
    im = Image.open(png_path).convert("RGB")
    pixels = im.load()
    w, h = im.size

    def is_white(x, y):
        r, g, b = pixels[x, y]
        return r >= threshold and g >= threshold and b >= threshold

    top = 0
    while top < h and all(is_white(x, top) for x in range(w)):
        top += 1
    bottom = h - 1
    while bottom > top and all(is_white(x, bottom) for x in range(w)):
        bottom -= 1
    left = 0
    while left < w and all(is_white(left, y) for y in range(top, bottom + 1)):
        left += 1
    right = w - 1
    while right > left and all(is_white(right, y) for y in range(top, bottom + 1)):
        right -= 1

    # If detection failed badly, keep original
    if right - left < w * 0.4 or bottom - top < h * 0.4:
        print(f"    trim skipped (bbox too small): {png_path.name}")
        return png_path

    cropped = im.crop((left, top, right + 1, bottom + 1))
    out = png_path.with_name(png_path.stem.replace("_raw", "") + "_trim.png")
    cropped.save(out, "PNG")
    print(f"    trim {png_path.name}: {w}x{h} -> {cropped.size[0]}x{cropped.size[1]}")
    return out


def render_pdf_pages(pdf_path: Path, out_dir: Path, dpi: int = 200):
    """Render each PDF page to PNG, then trim whitespace."""
    doc = fitz.open(pdf_path)
    paths = []
    out_dir.mkdir(parents=True, exist_ok=True)
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    for i in range(len(doc)):
        page = doc[i]
        pix = page.get_pixmap(matrix=mat, alpha=False)
        raw_path = out_dir / f"sheet_{i+1:02d}_raw.png"
        pix.save(str(raw_path))
        trimmed = trim_whitespace(raw_path)
        final = out_dir / f"sheet_{i+1:02d}.png"
        # Always copy trimmed result to final name
        Image.open(trimmed).save(final, "PNG")
        paths.append(final)

    doc.close()
    return paths


def make_mini_odg(sheet_pngs: list, out_odg: Path):
    """One draw:page per sheet; each page has that sheet in all 4 quadrants."""
    pic_names = [f"Pictures/sheet_{i+1:02d}.png" for i in range(len(sheet_pngs))]

    nsmap = {
        "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
        "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
        "svg": "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
        "xlink": "http://www.w3.org/1999/xlink",
        "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
        "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    }

    office_ns = nsmap["office"]
    draw_ns = nsmap["draw"]
    svg_ns = nsmap["svg"]
    xlink_ns = nsmap["xlink"]
    style_ns = nsmap["style"]
    fo_ns = nsmap["fo"]

    root = etree.Element("{%s}document-content" % office_ns, nsmap=nsmap)
    root.set("{%s}version" % office_ns, "1.3")
    etree.SubElement(root, "{%s}scripts" % office_ns)
    auto_styles = etree.SubElement(root, "{%s}automatic-styles" % office_ns)

    gs = etree.SubElement(auto_styles, "{%s}style" % style_ns)
    gs.set("{%s}name" % style_ns, "gr1")
    gs.set("{%s}family" % style_ns, "graphic")
    gp = etree.SubElement(gs, "{%s}graphic-properties" % style_ns)
    gp.set("{%s}stroke" % draw_ns, "none")
    gp.set("{%s}fill" % draw_ns, "none")

    body = etree.SubElement(root, "{%s}body" % office_ns)
    drawing = etree.SubElement(body, "{%s}drawing" % office_ns)

    for page_idx, pic_href in enumerate(pic_names):
        page = etree.SubElement(drawing, "{%s}page" % draw_ns)
        page.set("{%s}name" % draw_ns, f"page{page_idx+1}")
        page.set("{%s}style-name" % draw_ns, "dp1")
        page.set("{%s}master-page-name" % draw_ns, "Default")

        for qx, qy in QUADRANTS:
            frame = etree.SubElement(page, "{%s}frame" % draw_ns)
            frame.set("{%s}style-name" % draw_ns, "gr1")
            frame.set("{%s}layer" % draw_ns, "layout")
            frame.set("{%s}width" % svg_ns, CELL_W)
            frame.set("{%s}height" % svg_ns, CELL_H)
            frame.set("{%s}x" % svg_ns, f"{qx}cm")
            frame.set("{%s}y" % svg_ns, f"{qy}cm")

            image = etree.SubElement(frame, "{%s}image" % draw_ns)
            image.set("{%s}href" % xlink_ns, pic_href)
            image.set("{%s}type" % xlink_ns, "simple")
            image.set("{%s}show" % xlink_ns, "embed")
            image.set("{%s}actuate" % xlink_ns, "onLoad")

    content_xml = etree.tostring(
        root, xml_declaration=True, encoding="UTF-8", pretty_print=True
    )

    styles_root = etree.Element("{%s}document-styles" % office_ns, nsmap=nsmap)
    styles_root.set("{%s}version" % office_ns, "1.3")
    styles = etree.SubElement(styles_root, "{%s}styles" % office_ns)
    auto = etree.SubElement(styles_root, "{%s}automatic-styles" % office_ns)

    pl = etree.SubElement(auto, "{%s}page-layout" % style_ns)
    pl.set("{%s}name" % style_ns, "pm1")
    plp = etree.SubElement(pl, "{%s}page-layout-properties" % style_ns)
    plp.set("{%s}page-width" % fo_ns, PAGE_W)
    plp.set("{%s}page-height" % fo_ns, PAGE_H)
    plp.set("{%s}print-orientation" % style_ns, "portrait")

    master = etree.SubElement(styles_root, "{%s}master-styles" % office_ns)
    mp = etree.SubElement(master, "{%s}master-page" % style_ns)
    mp.set("{%s}name" % style_ns, "Default")
    mp.set("{%s}page-layout-name" % style_ns, "pm1")

    dp = etree.SubElement(styles, "{%s}style" % style_ns)
    dp.set("{%s}name" % style_ns, "dp1")
    dp.set("{%s}family" % style_ns, "drawing-page")

    styles_xml = etree.tostring(
        styles_root, xml_declaration=True, encoding="UTF-8", pretty_print=True
    )

    mimetype = b"application/vnd.oasis.opendocument.graphics"
    meta_xml = (
        b'<?xml version="1.0" encoding="UTF-8"?>\n'
        b'<office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        b'office:version="1.3"><office:meta></office:meta></office:document-meta>\n'
    )

    manifest = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">\n'
        '  <manifest:file-entry manifest:full-path="/" '
        'manifest:media-type="application/vnd.oasis.opendocument.graphics"/>\n'
        '  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>\n'
        '  <manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>\n'
        '  <manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>\n'
        '  <manifest:file-entry manifest:full-path="Pictures/" manifest:media-type=""/>\n'
    )
    for i in range(len(sheet_pngs)):
        manifest += (
            f'  <manifest:file-entry manifest:full-path="Pictures/sheet_{i+1:02d}.png" '
            f'manifest:media-type="image/png"/>\n'
        )
    manifest += "</manifest:manifest>\n"

    out_odg.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_odg, "w") as z:
        z.writestr("mimetype", mimetype, compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", content_xml)
        z.writestr("styles.xml", styles_xml)
        z.writestr("meta.xml", meta_xml)
        z.writestr("META-INF/manifest.xml", manifest.encode("utf-8"))
        for i, png in enumerate(sheet_pngs):
            z.write(png, f"Pictures/sheet_{i+1:02d}.png")


def process_volume(vol: int, dpi: int = 200):
    pdf = PDF_DIR / f"volume_{vol:02d}.pdf"
    if not pdf.exists():
        raise FileNotFoundError(f"Missing {pdf}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sheets = render_pdf_pages(pdf, tmp / "sheets", dpi=dpi)
        sheets = sheets[:4]
        if not sheets:
            raise RuntimeError("PDF has no pages")
        out = MINI_DIR / f"mini_volume_{vol:02d}.odg"
        make_mini_odg(sheets, out)
        print(f"  -> {out}  ({len(sheets)} sheets x 2x2, margins trimmed)")


def main():
    print("=" * 60)
    print("Kanji Zine - Mini Builder (2x2 on letter)")
    print("=" * 60)

    if fitz is None:
        print("ERROR: pymupdf is required.\n  py -m pip install pymupdf")
        return
    if Image is None:
        print("ERROR: Pillow is required.\n  py -m pip install Pillow")
        return

    if not PDF_DIR.is_dir():
        print(f"ERROR: {PDF_DIR} not found. Run odg_to_pdf.py first.")
        return

    print()
    print("Sheet images are auto-cropped (no PDF margin whitespace).")
    print("Each mini page = one sheet in all 4 corners (4\" x 5.25\").")
    print()
    print("Enter volume number(s):  1  |  1-3  |  1-89")

    user = input("\nVolume(s): ").strip()
    if "-" in user:
        start, end = map(int, user.split("-"))
    else:
        start = end = int(user)

    start = max(1, start)
    end = min(89, end)

    for vol in range(start, end + 1):
        print(f"\nVolume {vol:02d}")
        try:
            process_volume(vol)
        except Exception as e:
            print(f"  ERROR: {e}")

    print(f"\nDone. Minis are in: {MINI_DIR}/")
    print("Then run:  py odg_to_pdf.py")
    print("and choose minis (or volumes) when prompted.")


if __name__ == "__main__":
    main()
