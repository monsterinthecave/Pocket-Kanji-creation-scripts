# Pocket Kanji — creation scripts

Python pipeline that builds **printable 32-page US Letter zines** for all **2136 Jōyō kanji** (89 volumes × 24 kanji each): study pages, vocabulary pages, covers, LibreOffice Draw imposition, PDFs, and optional minis. Sorry for the slop readme.md. I really did not feel like creating one. 

> **This repo is the scripts + configs.**  
> Dictionary files, KanjiVG SVGs, and the font are **downloaded separately** (links below).

**Paper size:** US Letter (8.5 × 11 in), not A4.

---

## Table of contents

1. [What you need](#1-what-you-need)  
2. [Download data & tools](#2-download-data--tools)  
3. [Install Python packages](#3-install-python-packages)  
4. [Project layout](#4-project-layout)  
5. [Run order](#5-run-order)  
6. [Print tips](#6-print-tips)  
7. [Licences](#7-licences)  
8. [Troubleshooting](#8-troubleshooting)  

---

## 1. What you need

| Item | Required for |
|------|----------------|
| Windows recommended (paths tested there) | Running the pipeline |
| [Python 3.10+](https://www.python.org/downloads/) | All scripts |
| [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/) | Step 7+ (ODG → PDF) |
| Pip packages in `requirements.txt` | Drawing & ODG/PDF helpers |

---

## 2. Download data & tools

Put these **next to the scripts** unless noted.

### 2.1 Font — Noto Sans CJK JP Bold

Configs expect this exact name in the project root:

```text
NotoSansCJKjp-Bold.otf
```

| Link | |
|------|--|
| **Direct (Bold OTF)** | https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/Japanese/NotoSansCJKjp-Bold.otf |
| **Folder (all JP weights)** | https://github.com/notofonts/noto-cjk/tree/main/Sans/OTF/Japanese |
| **Repo / releases** | https://github.com/notofonts/noto-cjk |
| **Licence** | [SIL OFL 1.1](https://scripts.sil.org/OFL) |

### 2.2 KANJIDIC2 (kanji data)

| Link | |
|------|--|
| **Download (gzipped XML)** | http://www.edrdg.org/kanjidic/kanjidic2.xml.gz |
| **Project docs** | https://www.edrdg.org/wiki/index.php/KANJIDIC_Project |
| **Licence** | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) — [EDRDG licence](http://www.edrdg.org/edrdg/licence.html) |

```powershell
# decompress to kanjidic2.xml
tar -xf kanjidic2.xml.gz
```

### 2.3 JMdict (vocabulary)

| Link | |
|------|--|
| **Download English-only (gzipped)** | http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz |
| **Project page** | https://www.edrdg.org/wiki/JMdict-EDICT_Dictionary_Project.html |
| **EDRDG home** | https://www.edrdg.org |
| **Licence** | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

```powershell
tar -xf JMdict_e.gz
# result should be a file named JMdict_e (as in vocab_config.json)
```

### 2.4 KanjiVG (stroke-order SVGs)

| Link | |
|------|--|
| **Releases** | https://github.com/KanjiVG/kanjivg/releases |
| **Latest release** | https://github.com/KanjiVG/kanjivg/releases/latest |
| **Repo** | https://github.com/KanjiVG/kanjivg |
| **Docs site** | https://kanjivg.tagaini.net |
| **Licence** | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) © Ulrich Apel |

Download **`kanjivg-YYYYMMDD-main.zip`** (non-variant SVGs). Extract to:

```text
kanji/
  04e00.svg
  04e8c.svg
  ...
```

### 2.5 LibreOffice

| Link | |
|------|--|
| **Download** | https://www.libreoffice.org/download/download-libreoffice/ |

Needed for `odg_to_pdf.py` and editing `volume_master_template.odg`.

### Quick checklist

- [ ] `NotoSansCJKjp-Bold.otf`  
- [ ] `kanjidic2.xml`  
- [ ] `JMdict_e`  
- [ ] `kanji/*.svg` (KanjiVG main set)  
- [ ] LibreOffice installed  
- [ ] `pip install -r requirements.txt`  
- [ ] Your templates: `example.png`, `readingpage.png`, `fronttemplate.png`, `firsttemplate.png`, `backtemplate.png`, `backcover.png`, `volume_master_template.odg`  

---

## 3. Install Python packages

```powershell
py -m pip install -r requirements.txt
```

| Package | Role |
|---------|------|
| [Pillow](https://pypi.org/project/Pillow/) | Render study / vocab / cover PNGs |
| [svg.path](https://pypi.org/project/svg.path/) | Parse KanjiVG paths in preprocess |
| [lxml](https://pypi.org/project/lxml/) | Read/write ODG `content.xml` |
| [PyMuPDF](https://pypi.org/project/PyMuPDF/) | Render volume PDFs when building minis |

---

## 4. Project layout

```text
pocket-kanji-creation-scripts/
  README.md
  LICENSE
  LICENSES.md
  requirements.txt
  .gitignore
  1_preprocess_kanji.py          # or preprocess_kanji_improved.py
  2_create_kanji_pages.py
  3_generate_vocab_pages.py
  4_generate_front_covers.py
  5_assemble_volume_pages.py
  6_build_volume_odg.py
  7_odg_to_pdf.py
  8_build_minis.py
  config.json
  vocab_config.json
  front_config.json
  diagnose_odg_map.py
  fix_master_vocab_images.py
  # templates + master ODG (your art)
  # downloads: font, xml, kanji/   (not in git)
```

**32-page order per volume**

| Page | Content |
|------|---------|
| 01 | Front cover |
| 02 | `firsttemplate.png` |
| 03–26 | 24 study pages |
| 27–30 | 4 vocab pages |
| 31 | `backtemplate.png` (credits) |
| 32 | `backcover.png` |

---

## 5. Run order

```text
1  preprocess           → stroke_images/
2  create_kanji_pages   → output_kanji_pages/
3  generate_vocab       → output_vocab_pages/
4  generate_fronts      → output_front_covers/
5  assemble_volume      → volume_pages/vol_XX/
6  build_volume_odg     → output_volumes/*.odg
7  odg_to_pdf           → output_pdfs/          (choice 1 = volumes)
8  build_minis          → output_minis/
7  odg_to_pdf again     → output_mini_pdfs/     (choice 2 = minis)
```

```powershell
cd path\to\pocket-kanji-creation-scripts

py .\1_preprocess_kanji.py
py .\2_create_kanji_pages.py
py .\3_generate_vocab_pages.py
py .\4_generate_front_covers.py
py .\5_assemble_volume_pages.py
py .\6_build_volume_odg.py
py .\7_odg_to_pdf.py          # choice 1, e.g. volumes 1-89
py .\8_build_minis.py
py .\7_odg_to_pdf.py          # choice 2 for minis
```

Most scripts ask for a range: `1`, `1-3`, or `1-89`.

**After editing the master template or regenerating vocab:**  
delete `frame_map.json`, then re-run step 6.  
Helpers: `diagnose_odg_map.py`, `fix_master_vocab_images.py`.

---

## 6. Print tips

- Paper: **US Letter**  
- Scale: **100% / Actual size** (turn off “Fit to page”)  
- If the driver was left on A4, Windows may warn “made for a different paper size”  

---

## 7. Licences

Full detail: **[LICENSES.md](LICENSES.md)**

| Part | Licence |
|------|---------|
| Scripts in this repo | [MIT](LICENSE) |
| KANJIDIC2 / JMdict | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) © [EDRDG](https://www.edrdg.org) |
| KanjiVG | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) © Ulrich Apel |
| Noto Sans CJK | [SIL OFL 1.1](https://scripts.sil.org/OFL) |

Keep EDRDG + KanjiVG credits on generated zines and on any public download page.

---

## 8. Troubleshooting

| Problem | Fix |
|---------|-----|
| `Skipped (no SVG)` | Incomplete `kanji/` — re-extract KanjiVG **main** zip |
| `No module named 'PIL'` | `py -m pip install Pillow` (same `py` launcher you use to run scripts) |
| `No module named 'svg'` | `py -m pip install svg.path` |
| ODG “corrupt” in LibreOffice | Use the zip-preserving `6_build_volume_odg.py`; delete `frame_map.json` after master edits |
| Map fails (pages 27–30) | Vocab images in master are stale → `diagnose_odg_map.py` / `fix_master_vocab_images.py` |
| Minis skipped | Build volume PDFs first, then `8_build_minis.py` |

---

## Related

Finished printable packs may be distributed separately (e.g. itch) as **Pocket Kanji — 無料漢字ドリル — Free Kanji Drills**. This repository is the **creation pipeline** only.
