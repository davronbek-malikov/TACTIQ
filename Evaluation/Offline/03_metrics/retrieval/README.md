# 03 Metrikalar: Retrieval

RAG **to'g'ri chunk'larni topdimi?** RAG topgan Top-K golden dataset'dagi to'g'ri chunk'lar bilan solishtiriladi.
Oddiy Python, kutubxonasiz va LLM'siz: tez, bepul, har safar bir xil natija.

```
golden_dataset.json (to'g'ri chunk'lar)  ┐
                                         ├─> retrieval_eval.py -> results/
rag_results.json   (RAG topgan Top-10)   ┘
```

## Metrikalar (K = 5)

| Metrika | Savol | Formula |
|---|---|---|
| **Hit Rate@K** | Top-K da kamida bitta to'g'ri chunk bormi? | bor = 1, yo'q = 0 |
| **Precision@K** | Top-K ning qancha qismi to'g'ri? | to'g'ri topilganlar / K |
| **Recall@K** | To'g'ri chunk'larning qancha qismi topildi? | to'g'ri topilganlar / jami to'g'rilar |
| **MRR** | Birinchi to'g'ri chunk nechanchi o'rinda? | o'rtacha(1 / o'rin) |
| **nDCG@K** | To'g'ri chunk'lar qanchalik yuqorida? | DCG / IDCG, DCG = Σ 1 / log2(o'rin + 1) |

"Javobi yo'q" savollar hisoblanmaydi: ularda to'g'ri chunk yo'q.

## Fayllar

| # | Fayl | Nima qiladi |
|---|---|---|
| 1 | `metrics.py` | 5 ta formula. O'zini ishga tushirsangiz, qo'lda hisoblangan misolni ko'rsatadi |
| 2 | `retrieval_eval.py` | har bir savol jadvali, o'rtachalar (savol turlari bo'yicha ham), eng yomon 3 ta savol |

```bash
python Evaluation/Offline/03_metrics/retrieval/metrics.py
python Evaluation/Offline/03_metrics/retrieval/retrieval_eval.py
```

Natija: `results/retrieval_per_question.csv`, `results/retrieval_summary.json` (4-blokda threshold bilan solishtiriladi).
