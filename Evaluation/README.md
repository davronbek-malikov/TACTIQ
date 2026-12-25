# Evaluation

RAG tizimi qanchalik yaxshi ishlashini **raqam bilan** o'lchaymiz. Retrieval va Generation alohida baholanadi.

|  | **Retrieval** (to'g'ri chunk topildimi?) | **Generation** (javob yaxshimi?) |
|---|---|---|
| **Offline** (deploy'dan oldin, golden dataset) | Hit Rate@K, Precision@K, Recall@K, MRR, nDCG@K | Faithfulness, Answer Relevancy, Answer Correctness |
| **Online** (production, ground truth yo'q) | no-result rate, top score, latency | sampled LLM judge, feedback, latency, cost |

## Papkalar

```
Evaluation/
├── rag_adapter.py        mavjud RAG'ni chaqiradigan yagona interfeys
├── requirements.txt      versiyalar pin qilingan
├── .env.example          kerakli kalitlar nomi
├── Offline/
│   ├── 01_golden_dataset/        savol + reference javob + relevant chunk ID
│   ├── 02_rag_pipeline/          har bir savol RAG'ga: retrieve + generate
│   ├── 03_metrics/               retrieval (Python), generation (RAGAS), judge_calibration
│   ├── 04_threshold_check/       metrikalar chegaradan yuqorimi?
│   ├── 05_deploy_or_stop/        o'tdi -> deploy, o'tmadi -> to'xtatish (CI/CD)
│   └── 06_improvement_reranker/  yaxshilash va qayta o'lchash: oldin / keyin
├── Online/                       Arize Phoenix: real savollarni kuzatish (8 bosqich)
│   ├── 01_setup_phoenix/         Phoenix serveri (Docker) + kutubxonalar + .env
│   ├── 02_integration/           TACTIQ -> Phoenix: register(), LLM chaqiruvlari avtomatik trace
│   ├── 03_tracing/               har bir RAG qadami span: retrieval chunk'lari + score, LLM
│   ├── 04_operational_metrics/   tezlik (P50/P95), xatolar, narx, no-answer rate: ko'p trace bo'yicha
│   ├── 05_online_evals/          javob sifati: judge LLM real javoblarni baholaydi
│   ├── 06_user_feedback/         javob sifati: foydalanuvchining 👍/👎 bahosi
│   └── 07_monitoring_alerts/     chegara buzilsa Telegram'ga xabar
└── reports/
```

## rag_adapter.py

Evaluation script'lari RAG'ni faqat shu fayl orqali chaqiradi. `Retrieval_Generation/` kodi o'zgarmaydi.

| Funksiya | Qaytaradi |
|---|---|
| `retrieve(question, k=5)` | `[{chunk_id, text, score, source, page}]`: toza Top-K (`min_score` filtrisiz) |
| `generate(question, contexts)` | javob matni (05 prompt + 06 LLM) |
| `answer(question, k=5)` | `{question, answer, contexts, chunk_ids, latency_ms}`: RAG pipeline bilan bir xil (`min_score=0.3`) |

- **Generator:** `EVAL_GENERATOR_LLM` (default `gemini`). Zaxira LLM **yo'q**: har safar bir xil model ishlashi kerak, aks holda natijalarni solishtirib bo'lmaydi.
- **Judge:** `EVAL_JUDGE_LLM` (default `groq`, `gpt-oss-120b`): generator'dan kuchliroq, temperature=0.

## O'rnatish va ishga tushirish

```bash
pip install -r Evaluation/requirements.txt
python Evaluation/rag_adapter.py
```

Docker Qdrant ishlamasa, `.env` da `QDRANT_LOCAL_PATH=qdrant_local` qiling.

## Kutubxonalar

| Kutubxona | Nima uchun |
|---|---|
| `ragas` | Generation metrikalar (Faithfulness, Answer Relevancy, Correctness, Context Precision/Recall) |
| `pyyaml` | quality gate threshold'lari |

> **Muqobil:** generation'ni **DeepEval** kutubxonasi orqali ham baholasa bo'ladi. U xuddi shu metrikalarni
> (Faithfulness, Answer Relevancy) pytest testi ko'rinishida PASS / FAIL qilib beradi. Biz kodni sodda saqlash
> uchun faqat RAGAS'ni ishlatamiz, PASS / FAIL qarorini esa 4-blok (threshold tekshiruvi) qiladi.

Pin qilingan qo'shimcha versiyalar (`huggingface_hub`, `pyarrow`) RAG'ni buzmaslik uchun. Sabablari `requirements.txt` da yozilgan.
