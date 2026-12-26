"""
1-QADAM: Document Processing. Docling + OCR + Table Extraction.

Nima uchun kerak?
    Naive RAG PDF'dan faqat harflarni oladi: skan bo'sh qoladi, jadval esa aralash raqamlarga aylanadi.
    Bu qadam hujjatlarni RAG uchun toza, tuzilishi saqlangan matnga aylantiradi.

Foydasi:
    - Skan qilingan PDF ham o'qiladi (OCR)
    - Jadvalda qaysi raqam qaysi ustunga tegishli ekani saqlanadi
    - Sahifa raqami va metadata yo'qolmaydi

Natija:
    processed_documents/report_N.md, .json, .md.meta.json
    processed_documents/extracted_tables/table_N.csv

Ishga tushirish (Advanced_RAG/.venv):
    python Advanced_RAG/Document_Processing/step1_process_documents.py
"""

import json
from pathlib import Path

import pymupdf
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "processed_documents"
TABLES = OUTPUT / "extracted_tables"


def is_scanned(path: Path) -> bool:
    """PDF ichida umuman matn yo'q bo'lsa, u skan (rasm)."""
    if path.suffix != ".pdf":
        return False
    with pymupdf.open(path) as pdf:
        return not any(page.get_text().strip() for page in pdf)


def to_markdown(document) -> str:
    """Markdown. Har sahifa oldiga `<!-- page N -->` yoziladi: Naive RAG sahifa raqamini shundan oladi."""
    if not document.pages:  # DOCX'da sahifa tushunchasi yo'q
        return document.export_to_markdown(compact_tables=True)
    return "\n\n".join(f"<!-- page {number} -->\n\n" + document.export_to_markdown(page_no=number, compact_tables=True)
                       for number in document.pages)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    options = PdfPipelineOptions(do_ocr=True, do_table_structure=True)   # OCR + Table Extraction
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})

    table_number = 0
    for path in sorted((HERE / "input").glob("*.*")):
        document = converter.convert(path).document

        # 1) Markdown (RAG uchun) va JSON (to'liq tuzilish)
        (OUTPUT / f"{path.stem}.md").write_text(to_markdown(document), encoding="utf-8")
        document.save_as_json(OUTPUT / f"{path.stem}.json")

        # 2) Jadvallar -> DataFrame -> CSV
        tables = []
        for table in document.tables:
            table_number += 1
            name = f"table_{table_number}.csv"
            table.export_to_dataframe(doc=document).to_csv(TABLES / name, index=False, encoding="utf-8-sig")
            tables.append({"file": name, "page": table.prov[0].page_no if table.prov else None})

        # 3) Metadata: Naive RAG `<fayl>.meta.json` ni o'zi o'qiydi
        scanned = is_scanned(path)
        metadata = {"document_type": "scanned_pdf" if scanned else path.suffix[1:], "language": "en",
                    "source_file": path.name, "ocr": scanned, "pages": len(document.pages) or None, "tables": tables}
        (OUTPUT / f"{path.stem}.md.meta.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        print(f"{path.name:14} skan={scanned!s:5}  sahifa={metadata['pages']}  jadval={len(tables)}")

    print(f"\nTayyor: {OUTPUT}")


if __name__ == "__main__":
    main()
