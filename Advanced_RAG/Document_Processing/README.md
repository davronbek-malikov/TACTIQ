# Document Processing: Docling + OCR + Table Extraction

```text
input/ -> Docling (OCR + jadval) -> processed_documents/ -> Naive RAG indexing -> Qdrant
```

| Kirish | Turi |
|---|---|
| `report_1.pdf` | oddiy matnli PDF |
| `report_2.pdf` | skan qilingan PDF (faqat rasm) |
| `report_3.pdf` | jadvalli PDF |
| `report_4.docx` | Word |

Hujjatlardagi klub, ismlar va raqamlar to'qima.

## Ishga tushirish (loyiha ildizidan)

| Qadam | Muhit | Buyruq |
|---|---|---|
| 1. Hujjatlarni qayta ishlash | `Advanced_RAG/.venv` | `python Advanced_RAG/Document_Processing/step1_process_documents.py` |
| 2. Naive RAG'ga ulash | `.venv` | `python Advanced_RAG/Document_Processing/step2_index.py` |
| 3. Offline evaluation | `.venv` | `python Advanced_RAG/Document_Processing/step3_offline_eval.py` |
| 4. Online evaluation | `.venv` | `python Advanced_RAG/Document_Processing/step4_online_eval.py` |

2-4-qadamlar uchun Qdrant, 4-qadam uchun Phoenix ham ishlab turishi kerak.
2-qadam `tactiq_naive` va `tactiq_advanced` collection'larini yaratadi, asosiy `tactiq_documents` o'zgarmaydi.

## Markdown va JSON

| | Markdown | JSON |
|---|---|---|
| Matn, sarlavha, jadval | bor | bor |
| Koordinata (bbox), kolontitul | yo'q | bor (DOCX'da koordinata yo'q) |
| Hajmi (`report_3`) | 1.1 KB | 126 KB |
| Nima uchun | chunking va LLM | to'liq arxiv, aniq citation |
