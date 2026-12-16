# 04 Threshold tekshiruvi (Quality gate)

**RAG'ni deploy qilsa bo'ladimi?** Metrikalar oldindan kelishilgan chegaralar bilan solishtiriladi va aniq qaror chiqadi: PASS yoki FAIL.

```
retrieval_summary.json  ┐
                        ├─> quality_gate.py + thresholds.yaml -> PASS ✅ (exit 0) yoki FAIL ❌ (exit 1)
generation_summary.json ┘
```

## Fayllar

| # | Fayl | Nima qiladi |
|---|---|---|
| 1 | `thresholds.yaml` | har bir metrikaning minimal chegarasi (jamoa kelishib qo'yadi) |
| 2 | `quality_gate.py` | natijalarni chegaralar bilan solishtiradi, jadval chiqaradi, exit code qaytaradi |

## Chegaralar

| Metrika | Hozirgi natija | Chegara |
|---|---|---|
| Hit Rate@5 | 1.00 | ≥ 0.90 |
| Recall@5 | 0.95 | ≥ 0.85 |
| MRR | 0.91 | ≥ 0.80 |
| nDCG@5 | 0.89 | ≥ 0.80 |
| Faithfulness | 1.00 | ≥ 0.90 |
| Answer Relevancy | 0.87 | ≥ 0.75 |
| Answer Correctness | 0.84 | ≥ 0.75 |
| Refusal accuracy | 1.00 | ≥ 0.66 |

Qoida: chegara hozirgi natijadan biroz past. Juda yuqori bo'lsa, kichik tebranish ham FAIL beradi.
Juda past bo'lsa, haqiqiy yomonlashuv ham PASS bo'lib ketadi.
Precision@5 tekshirilmaydi: savolda 1-3 ta to'g'ri chunk bor, Top-5 da past chiqishi tabiiy.

## Exit code nima uchun kerak?

Dastur tugaganda operatsion tizimga raqam qaytaradi: `0` = muvaffaqiyat, `1` = xato.
CI (GitHub Actions) shu raqamga qaraydi: `1` bo'lsa, keyingi qadam (deploy) bajarilmaydi. Bu 5-blokda ishlatiladi.

```bash
python Evaluation/Offline/04_threshold_check/quality_gate.py
echo $?        # 0 = PASS, 1 = FAIL
```

Natija: `results/gate_report.json` (vaqt, qaror, har bir metrika).
