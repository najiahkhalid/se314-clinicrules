"""Render Assignment2_Report.docx to PDF with LibreOffice, compute contents page numbers, rasterise pages.

    python report/render_check.py [--images OUTDIR]
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"


def main() -> None:
    docx = ROOT / "Assignment2_Report.docx"
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", str(ROOT), str(docx)], check=True,
                   capture_output=True)
    pdf = ROOT / "Assignment2_Report.pdf"
    reader = PdfReader(str(pdf))
    texts = [" ".join((p.extract_text() or "").split()) for p in reader.pages]
    entries = json.loads((HERE / "toc_entries.json").read_text(encoding="utf-8"))
    pages, start = {}, 2  # skip title page and contents pages
    while start < len(texts) and "1 Introduction" not in texts[start][:200]:
        start += 1
    for e in entries:
        needle = " ".join(e["text"].split())
        for i in range(start, len(texts)):
            if needle in texts[i]:
                pages[e["id"]] = i + 1
                start = i
                break
    missing = [e["text"] for e in entries if e["id"] not in pages]
    (HERE / "toc_pages.json").write_text(json.dumps(pages, indent=1), encoding="utf-8")
    print(f"pages: {len(reader.pages)}; headings located: {len(pages)}/{len(entries)}; missing: {missing}")
    if "--images" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--images") + 1])
        out.mkdir(parents=True, exist_ok=True)
        doc = pdfium.PdfDocument(str(pdf))
        for i in range(len(doc)):
            doc[i].render(scale=1.1).to_pil().save(out / f"page-{i + 1:02d}.png")
        print("images in", out)


if __name__ == "__main__":
    main()
