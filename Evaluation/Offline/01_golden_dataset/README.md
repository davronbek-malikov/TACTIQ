# 01 Golden Dataset

**Golden dataset** = RAG uchun imtihon savollari va javob kaliti.
Qdrant'dagi mavjud hujjatlar asosida yoziladi (tashqaridan hujjat olinmaydi) va Qdrant'ga **qo'shilmaydi**.

Har bir yozuvda 3 ta asosiy narsa:

| Maydon | Qaysi metrika uchun |
|---|---|
| `question` | hammasi |
| `reference_answer` | Generation: Answer Correctness, Context Recall |
| `relevant_chunk_ids` | Retrieval: Hit Rate, Precision, Recall, MRR, nDCG |

Qo'shimcha: `id`, `question_uz`, `reference_answer_uz` (o'qish uchun), `metadata.type`
(simple / multi_hop / comparison / unanswerable).

## Ketma-ketlik

| # | Fayl | Nima qiladi | Natija |
|---|---|---|---|
| 1 | `step1_generate_synthetic.py` | tanlangan chunk'lardan LLM savol + reference javob yozadi; 3 ta "javobi yo'q" savol qo'lda | `golden_dataset_draft.json` |
| — | *inson* | draft'dagi savol va javoblarni tekshiradi, tuzatadi | `golden_dataset_draft.json` |
| 2 | `step2_find_missing_relevant.py` | har bir savol uchun retriever Top-10 + LLM taklifi (`relevant`) | `review.csv` |
| — | *inson* | `review.csv` da `relevant` ustunini tekshiradi (1 = chunk javobni aytadi) | `review.csv` |
| 3 | `step3_build_golden.py` | draft + `relevant = 1` chunk'lar → yakuniy dataset | `golden_dataset.json` |

Qoida: **LLM yaratadi, inson tasdiqlaydi.**

```bash
python Evaluation/Offline/01_golden_dataset/step1_generate_synthetic.py
python Evaluation/Offline/01_golden_dataset/step2_find_missing_relevant.py
python Evaluation/Offline/01_golden_dataset/step3_build_golden.py
```

> `step1` ni qayta ishga tushirmang: draft qaytadan yoziladi va qo'lda qilingan tuzatishlar o'chadi.
> Savol o'zgarsa, `step2` ni qayta ishga tushiring (retriever Top-10 ham o'zgaradi).

## review.csv ustunlari

| Ustun | Qayerdan | Golden dataset'ga o'tadimi |
|---|---|---|
| `id`, `question`, `question_uz`, `reference_answer` | draft | ✅ |
| `chunk_id` | Qdrant | ✅ (`relevant = 1` bo'lsa) |
| `rank`, `score` | retriever (cosine similarity) | ❌ tekshiruv uchun |
| `source`, `chunk_text` | Qdrant payload | ❌ tekshiruv uchun |
| `marked_by` | `source` = savol shu chunk'dan yozilgan, `llm` = LLM taklifi | ❌ |
| `relevant` | **inson qarori** | filtr |

Tekshirishda faqat 4 ta ustunga qarang: `question` → `reference_answer` → `chunk_text` → `relevant`.
