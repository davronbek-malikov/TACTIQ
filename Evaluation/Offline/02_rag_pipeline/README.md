# 02 RAG Pipeline

Golden dataset'dagi har bir savol **RAG'ga beriladi** va natija saqlanadi.
Bu yerda hech narsa **baholanmaydi**: faqat yig'iladi. Baholash 3-blokda (`03_metrics/`).

```
golden_dataset.json  ->  run_rag.py  ->  results/rag_results.json
   (savollar)          (RAG ishlaydi)     (RAG nima topdi va nima javob berdi)
```

## Har bir savol uchun nima saqlanadi

| Maydon | Qayerdan | Keyin nima uchun |
|---|---|---|
| `retrieved` | `rag_adapter.retrieve(k=10)`: Top-10 chunk (chunk_id, score, source_path) tartibi bilan | **Retrieval** metrikalar: Recall@K, MRR, nDCG |
| `answer` | `rag_adapter.answer(k=5)`: RAG javobi | **Generation** metrikalar: Correctness, Relevancy |
| `contexts` | LLM'ga berilgan chunk matnlari (`min_score=0.3` dan o'tganlari) | **Faithfulness**: javob shu matnlarga asoslanganmi |
| `latency_ms` | to'liq javob vaqti (retrieve + LLM) | threshold tekshiruvi: p95 latency |

- Generator: `gemini` (`EVAL_GENERATOR_LLM`), zaxira LLM yo'q: har safar bir xil model.
- Savollar orasida 5 s pauza: Gemini bepul limiti (minutiga ~15 so'rov). 429 kelsa 30 s kutib qayta uriniladi.
  Kutish vaqti latency'ga **kirmaydi**.

```bash
python Evaluation/Offline/02_rag_pipeline/run_rag.py
```
