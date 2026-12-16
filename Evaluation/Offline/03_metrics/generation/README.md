# 03 Metrikalar: Generation (RAGAS)

RAG **to'g'ri javob yozdimi?** Javobni oddiy kod bilan solishtirib bo'lmaydi ("8 gol" = "eight goals"),
shuning uchun ma'noni **judge LLM** baholaydi. RAGAS judge'ni tayyor savollar bilan chaqirib, 0-1 ball qo'yadi.

```
golden_dataset.json (to'g'ri javob)          ┐
                                             ├─> ragas_eval.py (judge LLM) -> results/
rag_results.json   (RAG javobi + chunk'lar)  ┘
```

## Metrikalar

| Metrika | Savol | Nimani solishtiradi | Qanday hisoblanadi |
|---|---|---|---|
| **Faithfulness** | Javob chunk'larga asoslanganmi? (hallucination) | javob ↔ chunk'lar | javobni faktlarga bo'ladi, har bir fakt chunk'da bormi: tasdiqlangan / jami |
| **Answer Relevancy** | Javob savolga mosmi? | savol ↔ javob | javobdan 3 ta savol qayta tuzadi va asl savolga o'xshashligini (embedding) o'lchaydi |
| **Answer Correctness** | Javob to'g'rimi? | javob ↔ to'g'ri javob | faktlar mosligi (75%) + ma'no o'xshashligi (25%) |

**"Javobi yo'q" savollar** (3 ta) LLM'siz tekshiriladi: RAG "I don't know" dedimi? (`refusal_accuracy`)

Context Precision / Recall (RAGAS'da bor) ishlatilmaydi: retrieval'ni `03_metrics/retrieval/` aniq chunk_id bilan o'lchadi.

## Muhim

- Judge: **Gemini `gemini-3.1-flash-lite`**, temperature 0. Generator (`gemini-3.5-flash-lite`) dan boshqa model.
  Bepul tarif limitlari sabab boshqa judge'lar ishlamadi: Groq `gpt-oss-120b` kuniga 100 ta so'rov,
  `gemini-3-flash-preview` kuniga 20 ta so'rov beradi, bizga esa ~176 ta kerak (22 savol x ~8 chaqiruv).
  Limitga (429) tushsa, skript 30 s kutib qayta uradi.
- Eslatma: judge va generator bir oiladan (Gemini). Judge o'z oilasining javobini biroz maqtashi mumkin
  (self-preference bias): buni `judge_calibration/` da inson bahosi bilan tekshiramiz.
- Judge javoblari `.ragas_cache/` ga yoziladi: limit tugab to'xtasa, qayta ishga tushiring, tayyorlari qayta hisoblanmaydi.
- Answer Relevancy embedding'ga bog'liq (MiniLM): to'g'ri javob ham 0.5 atrofida chiqishi mumkin. Uni boshqa
  metrikalar bilan birga o'qing.
- Judge ham xato qiladi: unga qanchalik ishonish mumkinligini `judge_calibration/` tekshiradi.

**Muqobil:** **DeepEval** kutubxonasi ham xuddi shu metrikalarni hisoblaydi (pytest ko'rinishida). Kod sodda bo'lishi uchun
faqat RAGAS ishlatamiz, PASS / FAIL qarorini 4-blok qiladi.

```bash
python Evaluation/Offline/03_metrics/generation/ragas_eval.py
```

Natija: `results/generation_per_question.csv`, `results/generation_summary.json` (4-blokda threshold bilan solishtiriladi).
