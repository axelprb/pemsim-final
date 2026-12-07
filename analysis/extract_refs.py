"""Ekstrak teks dari bahan referensi dosen (ppt, pptx, pdf, xls, xlsm) ke runs/refs_text/*.txt.

Pemakaian: .venv\\Scripts\\python.exe -I analysis\\extract_refs.py
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "refs_text"
OUT.mkdir(parents=True, exist_ok=True)
SRC = [ROOT / "JerryBanks", ROOT / "Resources Simulation"]


def pptx_text(p):
    out = []
    with zipfile.ZipFile(p) as z:
        slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                        key=lambda n: int(re.findall(r"\d+", n)[-1]))
        for i, n in enumerate(slides, 1):
            xml = z.read(n).decode("utf-8", "ignore")
            paras = re.findall(r"<a:p>(.*?)</a:p>", xml, re.S)
            lines = ["".join(re.findall(r"<a:t>(.*?)</a:t>", para)) for para in paras]
            lines = [l for l in lines if l.strip()]
            out.append(f"--- slide {i}\n" + "\n".join(lines))
    return "\n".join(out)


def ppt_text(p):
    """PowerPoint 97-2003: ambil TextCharsAtom (UTF-16) dan TextBytesAtom (latin-1) dari stream."""
    import olefile
    ole = olefile.OleFileIO(str(p))
    data = ole.openstream("PowerPoint Document").read()
    out, i = [], 0
    while i + 8 <= len(data):
        rec_ver_inst = int.from_bytes(data[i:i + 2], "little")
        rec_type = int.from_bytes(data[i + 2:i + 4], "little")
        rec_len = int.from_bytes(data[i + 4:i + 8], "little")
        body = data[i + 8:i + 8 + rec_len]
        if rec_type == 0x0FA0:      # TextCharsAtom
            out.append(body.decode("utf-16-le", "ignore"))
        elif rec_type == 0x0FA8:    # TextBytesAtom
            out.append(body.decode("latin-1", "ignore"))
        if (rec_ver_inst & 0x000F) == 0x000F:   # container: masuk ke dalam
            i += 8
        else:
            i += 8 + rec_len
    return "\n".join(t.replace("\r", "\n") for t in out if t.strip())


def pdf_text(p):
    return subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(p), "-"],
                          capture_output=True, text=True, encoding="utf-8").stdout


def xls_text(p):
    import xlrd
    wb = xlrd.open_workbook(str(p), formatting_info=False)
    out = []
    for sh in wb.sheets():
        out.append(f"=== sheet: {sh.name} ({sh.nrows}x{sh.ncols})")
        for r in range(min(sh.nrows, 60)):
            vals = [str(v) for v in sh.row_values(r)[:14]]
            if any(v.strip() for v in vals):
                out.append(" | ".join(vals))
    return "\n".join(out)


def xlsm_text(p):
    import openpyxl
    wb = openpyxl.load_workbook(str(p), data_only=True, read_only=True)
    out = []
    for ws in wb.worksheets:
        out.append(f"=== sheet: {ws.title}")
        for k, row in enumerate(ws.iter_rows(values_only=True)):
            if k >= 60:
                break
            vals = ["" if v is None else str(v) for v in row[:14]]
            if any(v.strip() for v in vals):
                out.append(" | ".join(vals))
    return "\n".join(out)


HANDLERS = {".pptx": pptx_text, ".ppt": ppt_text, ".pdf": pdf_text, ".xls": xls_text, ".xlsm": xlsm_text}

for folder in SRC:
    for p in sorted(folder.rglob("*")):
        h = HANDLERS.get(p.suffix.lower())
        if not h:
            print(f"skip  {p.relative_to(ROOT)}")
            continue
        try:
            txt = h(p)
        except Exception as e:  # file rusak / format tak terduga
            txt = f"[gagal ekstrak: {e}]"
        name = (p.parent.name + "__" + p.stem).replace(" ", "_") + ".txt"
        (OUT / name).write_text(txt, encoding="utf-8")
        print(f"{len(txt):8d}  {p.relative_to(ROOT)}")
