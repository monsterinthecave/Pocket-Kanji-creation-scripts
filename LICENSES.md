# Licences & attribution

This repository mixes **your/MIT-licensed scripts** with **third-party data** that has its own terms. Generated zines must credit the data sources.

---

## 1. Scripts in this repo (MIT)

- **Covered:** Python pipeline scripts, JSON configs, documentation in this repo  
- **Licence file:** [LICENSE](LICENSE)  
- **Does not cover:** dictionary XML, KanjiVG SVGs, or fonts you download separately  

---

## 2. KANJIDIC2 & JMdict — EDRDG

| | |
|--|--|
| **Works** | [KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project), [JMdict](https://www.edrdg.org/wiki/JMdict-EDICT_Dictionary_Project) |
| **Copyright** | Electronic Dictionary Research and Development Group (EDRDG) |
| **Licence** | [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (CC BY-SA 4.0) |
| **Official licence page** | http://www.edrdg.org/edrdg/licence.html |
| **Project hub** | https://www.edrdg.org |

**You must** credit EDRDG when you distribute products that use significant extracts (kanji readings/meanings, vocab lists).

**Downloads**

- KANJIDIC2 (gzipped XML): http://www.edrdg.org/kanjidic/kanjidic2.xml.gz  
- JMdict English-only (gzipped): http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz  
- JMdict project overview: https://www.edrdg.org/wiki/JMdict-EDICT_Dictionary_Project.html  

Decompress before use:

```powershell
# Example (Windows with tar, or 7-Zip / gunzip)
tar -xf kanjidic2.xml.gz
tar -xf JMdict_e.gz
```

Place as `kanjidic2.xml` and `JMdict_e` next to the scripts (names match the configs).

---

## 3. KanjiVG — stroke order SVGs

| | |
|--|--|
| **Work** | Kanji vector graphics / stroke order |
| **Copyright** | Ulrich Apel |
| **Licence** | [Creative Commons Attribution-ShareAlike 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (CC BY-SA 3.0) |
| **Site** | https://kanjivg.tagaini.net |
| **GitHub** | https://github.com/KanjiVG/kanjivg |
| **COPYING** | https://github.com/KanjiVG/kanjivg/blob/master/COPYING |

**Quirks**

- Version is **3.0**, not 4.0 (unlike EDRDG).  
- Progressive stroke images generated from these SVGs are **adaptations** → keep attribution; treat the stroke diagrams under BY-SA 3.0 when redistributing that material.  
- Do not imply endorsement by Apel / KanjiVG.  
- Commercial use is allowed (no NC clause).  

**Download**

- Releases: https://github.com/KanjiVG/kanjivg/releases  
- Prefer **`kanjivg-YYYYMMDD-main.zip`** (non-variant SVGs)  
- Example recent asset pattern:  
  https://github.com/KanjiVG/kanjivg/releases/latest  

Extract so you get:

```text
kanji/
  04e00.svg
  04e8c.svg
  ...
```

Filenames are Unicode code points in hex.

---

## 4. Noto Sans CJK JP Bold — font

| | |
|--|--|
| **Font** | `NotoSansCJKjp-Bold.otf` |
| **Project** | [notofonts/noto-cjk](https://github.com/notofonts/noto-cjk) |
| **Licence** | [SIL Open Font License 1.1](https://scripts.sil.org/OFL) |

**Download**

- Japanese OTF folder:  
  https://github.com/notofonts/noto-cjk/tree/main/Sans/OTF/Japanese  
- Direct file (Bold):  
  https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/Japanese/NotoSansCJKjp-Bold.otf  
- Releases / other formats: https://github.com/notofonts/noto-cjk/releases  

Put `NotoSansCJKjp-Bold.otf` in the project root (or change the `"font"` paths in the JSON configs).

---

## 5. LibreOffice

- Used only to convert `.odg` → `.pdf` (and optionally to edit the master template).  
- https://www.libreoffice.org/download/download-libreoffice/  
- Licence: MPL / LGPL (LibreOffice’s own terms). Not bundled here.

---

## 6. Short credit block (print / itch)

Use something like this on the zine outro and store page:

```text
Kanji data: KANJIDIC2 · Vocabulary: JMdict
© Electronic Dictionary Research and Development Group (EDRDG)
CC BY-SA 4.0 · https://www.edrdg.org

Stroke order diagrams: KanjiVG
© Ulrich Apel · CC BY-SA 3.0
https://kanjivg.tagaini.net
```

Even shorter (print):

```text
Data: KANJIDIC2 & JMdict © EDRDG (CC BY-SA 4.0)
Stroke order: KanjiVG © Ulrich Apel (CC BY-SA 3.0)
edrdg.org · kanjivg.tagaini.net
```

---

## 7. Summary table

| Component | Licence | Must attribute? |
|-----------|---------|-----------------|
| This repo’s scripts | MIT | Per MIT notice |
| KANJIDIC2 / JMdict | CC BY-SA **4.0** | Yes (EDRDG) |
| KanjiVG SVGs / stroke art | CC BY-SA **3.0** | Yes (Ulrich Apel) |
| Noto Sans CJK | SIL OFL 1.1 | Per OFL |
| LibreOffice | MPL/LGPL | N/A (tool only) |
