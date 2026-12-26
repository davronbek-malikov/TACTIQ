"""
2-QADAM: processed_documents'ni Naive RAG'ga ulash.

Nima uchun kerak?
    Taqqoslash adolatli bo'lishi uchun ikkala bazada hamma narsa bir xil, faqat hujjatni O'QISH usuli farq qiladi:
        tactiq_naive     = asosiy baza + input/                 (PyMuPDF, python-docx)
        tactiq_advanced  = asosiy baza + processed_documents/   (Docling + OCR + jadval)

Foydasi:
    - Naive RAG'ning o'z indexing pipeline'i ishlaydi: chunking va embedding o'zgarmaydi
    - Asosiy `tactiq_documents` bazasiga tegilmaydi

Natija:
    Qdrant'da 2 ta collection

Ishga tushirish (asosiy .venv):
    python Advanced_RAG/Document_Processing/step2_index.py
"""

import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "Indexing"))
from indexing_pipeline import get_settings, run_indexing_pipeline  # Naive RAG
from qdrant_client.models import PointStruct
from vector_database import QdrantStore, create_qdrant_client

BASE = "tactiq_documents"
FOLDERS = {"tactiq_naive": HERE / "input", "tactiq_advanced": HERE / "processed_documents"}


def copy_base(client, target: str) -> None:
    """Asosiy bazani vector'lari bilan ko'chiradi (qayta embedding qilinmaydi). Collection bor bo'lsa, tegmaydi."""
    dimension = QdrantStore(client, BASE).get_vector_dimension()
    if not QdrantStore(client, target).ensure_collection(dimension):
        return
    offset = None
    while True:
        points, offset = client.scroll(BASE, limit=500, offset=offset, with_payload=True, with_vectors=True)
        client.upsert(target, [PointStruct(id=p.id, vector=p.vector, payload=p.payload) for p in points], wait=True)
        if offset is None:
            return


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    settings = get_settings()
    client = create_qdrant_client(settings.qdrant_url, settings.qdrant_api_key, settings.qdrant_local_path)
    for collection, folder in FOLDERS.items():
        copy_base(client, collection)
        run_indexing_pipeline(replace(settings, qdrant_collection=collection), data_dir=folder,
                              qdrant_store=QdrantStore(client, collection), save_chunks=False)
    client.close()


if __name__ == "__main__":
    main()
