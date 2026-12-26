"""
3-QADAM: OFFLINE EVALUATION. Naive va Advanced bir xil savollarda taqqoslanadi.

Nima uchun kerak?
    "Docling yaxshiroq" degan gapni raqam bilan tekshiramiz. Savollar, chunking, embedding va LLM bir xil.

Foydasi:
    - Retrieval: to'g'ri hujjatning to'g'ri sahifasi topildimi (hit_rate@5, MRR)
    - Generation: javob to'g'rimi (RAGAS, Evaluation/ papkasidagi kod)
    - Eski golden dataset ham tekshiriladi: yangi hujjatlar eski savollarni buzmadimi?

Natija:
    results/offline.json, results/<collection>/ (har bir savol)

Ishga tushirish (asosiy .venv):
    python Advanced_RAG/Document_Processing/step3_offline_eval.py
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
EVALUATION = HERE.parents[1] / "Evaluation"
OFFLINE = EVALUATION / "Offline"
sys.path[:0] = [str(EVALUATION), str(OFFLINE / "02_rag_pipeline"), str(OFFLINE / "03_metrics" / "retrieval"),
                str(OFFLINE / "03_metrics" / "generation")]
import rag_adapter
import ragas_eval
import run_rag
from metrics import hit_rate, recall_at_k, reciprocal_rank

GOLDEN = HERE / "golden_questions.json"
OLD_GOLDEN = OFFLINE / "01_golden_dataset" / "golden_dataset.json"
K = 5


def mean(values):
    return round(sum(values) / len(values), 3)


def retrieval_scores() -> dict:
    """Yangi savollar: to'g'ri joy = (hujjat, sahifa). Eski savollar: to'g'ri joy = chunk_id."""
    hits, ranks = [], []
    for item in json.loads(GOLDEN.read_text(encoding="utf-8")):
        if item["metadata"]["type"] == "unanswerable":
            continue
        found = [(Path(c["source"]).stem, c["page"]) for c in rag_adapter.retrieve(item["question"], K)]
        relevant = {(item["source"], item["page"])}
        hits.append(hit_rate(found, relevant, K))
        ranks.append(reciprocal_rank(found, relevant, K))

    old = [recall_at_k([c["chunk_id"] for c in rag_adapter.retrieve(item["question"], K)], set(item["relevant_chunk_ids"]), K)
           for item in json.loads(OLD_GOLDEN.read_text(encoding="utf-8")) if item["relevant_chunk_ids"]]
    return {"hit_rate@5": mean(hits), "mrr": mean(ranks), "eski_golden_recall@5": mean(old)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    settings, summary = rag_adapter._settings, {}
    for collection in ["tactiq_naive", "tactiq_advanced"]:
        print(f"\n########## {collection}")
        rag_adapter._settings = replace(settings, qdrant_collection=collection)
        folder = RESULTS / collection
        folder.mkdir(parents=True, exist_ok=True)
        scores = retrieval_scores()

        # Evaluation/ dagi tayyor skriptlar, faqat fayl yo'llari boshqa
        run_rag.GOLDEN_FILE = ragas_eval.GOLDEN_FILE = GOLDEN
        run_rag.RESULTS_FILE = ragas_eval.RAG_FILE = folder / "rag_results.json"
        ragas_eval.RESULTS_DIR = folder
        run_rag.main()
        ragas_eval.main()
        summary[collection] = scores | json.loads((folder / "generation_summary.json").read_text(encoding="utf-8"))

    (RESULTS / "offline.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    naive, advanced = summary["tactiq_naive"], summary["tactiq_advanced"]
    print(f"\n{'':24}{'Naive':>10}{'Advanced':>10}")
    for name in naive:
        print(f"{name:24}{naive[name]!s:>10.10}{advanced[name]!s:>10.10}")


if __name__ == "__main__":
    main()
