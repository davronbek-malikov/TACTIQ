# Offline Evaluation

RAG **deploy'dan oldin**, golden dataset (to'g'ri javobi ma'lum savollar) bilan o'lchanadi.
Retrieval va Generation **alohida** baholanadi: xato qidiruvdami yoki LLM'dami, shunda ko'rinadi.

```
[1 Golden dataset] -> [2 RAG pipeline] -> [3 Metrikalar] -> [4 Threshold tekshiruvi] -> [5 Deploy / To'xtatish]
                            ^                                                                  |
                            +---------------- [6 Yaxshilash: reranker] <--- o'tmadi -----------+
```

## Ketma-ketlik

| # | Papka | Nima | Holati |
|---|---|---|---|
| 0 | [`../rag_adapter.py`](../rag_adapter.py) | mavjud RAG'ni chaqiradigan yagona interfeys: `retrieve`, `generate`, `answer` | ✅ |
| 1 | [`01_golden_dataset/`](01_golden_dataset/README.md) | savol + reference javob + relevant chunk ID | ✅ |
| 2 | [`02_rag_pipeline/`](02_rag_pipeline/README.md) | har bir savol RAG'ga beriladi: retrieve (chunk'lar) + generate (javob) | ✅ |
| 3 | `03_metrics/` | RAG natijasi golden dataset bilan solishtiriladi | ⏳ |
|   | [`03_metrics/retrieval/`](03_metrics/retrieval/README.md) | Hit Rate, Precision, Recall, MRR, nDCG (oddiy Python) | ✅ |
|   | `03_metrics/generation/` | RAGAS: Faithfulness, Answer Relevancy, Answer Correctness (muqobil: DeepEval) | ✅ |
|   | `03_metrics/judge_calibration/` | LLM judge bahosi vs inson bahosi (agreement, Cohen's kappa) | ✅ |
| 4 | `04_threshold_check/` | Quality gate: har bir metrika chegaradan yuqorimi? (`thresholds.yaml`, `quality_gate.py`) | ✅ |
| 5 | `05_deploy_or_stop/` | quality gate + regression test -> deploy yoki to'xtatish (CI/CD, GitHub Actions) | ✅ |
| 6 | `06_improvement_reranker/` | o'tmasa: tizimni yaxshilash (reranker) va qayta o'lchash, oldin / keyin | ⏳ |

Har bir qadam o'zidan oldingisining natijasidan foydalanadi.
