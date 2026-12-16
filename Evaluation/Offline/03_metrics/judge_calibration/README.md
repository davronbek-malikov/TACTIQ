# 03 Metrikalar: Judge Calibration

**LLM judge'ga ishonsa bo'ladimi?** RAGAS ballarini LLM qo'ydi, LLM esa xato qiladi.
Bir marta inson bahosi bilan solishtiramiz: judge inson bilan ko'p hollarda kelishsa, keyingi safar faqat judge'ning o'zi bilan baholaymiz.

```
generation_per_question.csv (judge balli) ┐
                                          ├─> step1 -> human_labels.csv (inson 1/0 qo'yadi) -> step2 -> results/
golden_dataset.json (to'g'ri javob)       ┘
```

## Ketma-ketlik

| # | Fayl | Nima qiladi |
|---|---|---|
| 1 | `step1_make_label_sheet.py` | savol, to'g'ri javob, RAG javobi va judge ballini bitta jadvalga yig'adi. Fayl bor bo'lsa, qayta yozmaydi |
| 2 | `human_labels.csv` | inson `human_label` ga 1 (to'g'ri) yoki 0 (noto'g'ri) qo'yadi, `note` ga sababini yozadi |
| 3 | `step2_compare.py` | judge qarori (answer_correctness >= 0.7) bilan inson bahosini solishtiradi |

## Ko'rsatkichlar

| Ko'rsatkich | Ma'nosi |
|---|---|
| **Agreement** | judge va inson bir xil qaror qilgan savollar ulushi |
| **Cohen's kappa** | tasodifan mos kelishni chiqarib tashlagan agreement. 0.4–0.6 o'rtacha, 0.6–0.8 yaxshi, > 0.8 juda yaxshi |
| **Juda qattiq** | judge to'g'ri javobni rad etdi |
| **Juda yumshoq** | judge xato javobni o'tkazib yubordi (bu xavfliroq) |

Nima uchun faqat agreement yetmaydi: javoblarning 90% i to'g'ri bo'lsa, hammasiga "to'g'ri" deydigan judge ham 90% agreement oladi.
Kappa shu tasodifiy moslikni chiqarib tashlaydi.

Faithfulness kalibrlanmadi: hamma javob 1.00 oldi, uni tekshirish uchun har bir faktni chunk'lar bilan qo'lda solishtirish kerak.

```bash
python Evaluation/Offline/03_metrics/judge_calibration/step1_make_label_sheet.py
python Evaluation/Offline/03_metrics/judge_calibration/step2_compare.py
```

Natija: `results/calibration_summary.json`.
