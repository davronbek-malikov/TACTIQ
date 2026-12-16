"""
RETRIEVAL EVALUATION: RAG to'g'ri chunk'larni topdimi? (golden dataset bilan solishtirish)

Nima uchun kerak?
    2-blokda RAG har bir savol uchun Top-10 chunk topdi. Endi ularni golden dataset'dagi
    to'g'ri chunk'lar bilan solishtiramiz va 5 ta metrikani hisoblaymiz.

Foydasi:
    - Qidiruv sifati raqam bilan ko'rinadi (masalan Recall@5 = 0.82)
    - Savol turlari bo'yicha (simple / multi_hop / comparison) qayerda zaif ekanimiz ko'rinadi
    - Eng yomon 3 ta savol chunk'lari bilan chiqadi: NIMA UCHUN topilmaganini tahlil qilamiz (error analysis)

"Javobi yo'q" savollar bu yerda hisoblanmaydi: ularda to'g'ri chunk yo'q.

Natija:
    results/retrieval_per_question.csv   (har bir savol)
    results/retrieval_summary.json       (o'rtachalar: 4-blokda threshold bilan solishtiriladi)

Ishga tushirish:
    python Evaluation/Offline/03_metrics/retrieval/retrieval_eval.py
"""

import csv
import json
import sys
from pathlib import Path

from metrics import hit_rate, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank

HERE = Path(__file__).resolve().parent
OFFLINE = HERE.parents[1]
GOLDEN_FILE = OFFLINE / "01_golden_dataset" / "golden_dataset.json"     # to'g'ri javoblar
RAG_FILE = OFFLINE / "02_rag_pipeline" / "results" / "rag_results.json"  # RAG nima topdi
RESULTS_DIR = HERE / "results"
K = 5

METRICS = {
    f"hit_rate@{K}": hit_rate,
    f"precision@{K}": precision_at_k,
    f"recall@{K}": recall_at_k,
    "mrr": reciprocal_rank,
    f"ndcg@{K}": ndcg_at_k,
}


def average(rows: list[dict], name: str) -> float:
    return sum(r[name] for r in rows) / len(rows)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    golden = {item["id"]: item for item in json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))}
    rag_results = json.loads(RAG_FILE.read_text(encoding="utf-8"))

    # 1) Har bir savol uchun 5 ta metrika
    rows = []
    for result in rag_results:
        item = golden[result["id"]]
        if item["metadata"]["type"] == "unanswerable":  # to'g'ri chunk yo'q: retrieval'ni o'lchab bo'lmaydi
            continue
        retrieved = [c["chunk_id"] for c in result["retrieved"]]
        relevant = set(item["relevant_chunk_ids"])
        row = {"id": item["id"], "type": item["metadata"]["type"], "question": item["question"]}
        for name, metric in METRICS.items():
            row[name] = round(metric(retrieved, relevant, K), 3)
        rows.append(row)

    # 2) Har bir savol jadvali
    names = list(METRICS)
    print(f"{'id':4} {'turi':11} " + " ".join(f"{n:>12}" for n in names))
    for r in rows:
        print(f"{r['id']:4} {r['type']:11} " + " ".join(f"{r[n]:>12.2f}" for n in names))

    # 3) O'rtachalar: hammasi + savol turlari bo'yicha
    summary = {n: round(average(rows, n), 3) for n in names}
    print("\n" + "-" * (17 + 13 * len(names)))
    print(f"{'O`RTACHA':16} " + " ".join(f"{summary[n]:>12.2f}" for n in names) + f"   ({len(rows)} ta savol)")
    for qtype in ["simple", "multi_hop", "comparison"]:
        group = [r for r in rows if r["type"] == qtype]
        print(f"  {qtype:14} " + " ".join(f"{average(group, n):>12.2f}" for n in names) + f"   ({len(group)} ta)")

    # 4) Error analysis: eng yomon 3 ta savol (avval Recall, keyin nDCG bo'yicha)
    print(f"\nEng yomon 3 ta savol (Top-{K}, ✓ = to'g'ri chunk):")
    rag_by_id = {r["id"]: r for r in rag_results}
    for r in sorted(rows, key=lambda r: (r[f"recall@{K}"], r[f"ndcg@{K}"]))[:3]:
        relevant = set(golden[r["id"]]["relevant_chunk_ids"])
        print(f"\n  {r['id']} [{r['type']}] recall={r[f'recall@{K}']:.2f}  {r['question']}")
        for rank, c in enumerate(rag_by_id[r["id"]]["retrieved"][:K], start=1):
            mark = "✓" if c["chunk_id"] in relevant else " "
            print(f"     {mark} {rank}. {c['score']:.3f}  {c['source_path']}")
        missed = [s for s, cid in zip(golden[r["id"]]["metadata"]["sources"], golden[r["id"]]["relevant_chunk_ids"])
                  if cid not in [c["chunk_id"] for c in rag_by_id[r["id"]]["retrieved"][:K]]]
        if missed:
            print(f"     topilmadi: {', '.join(missed)}")

    # 5) Saqlash
    RESULTS_DIR.mkdir(exist_ok=True)
    with (RESULTS_DIR / "retrieval_per_question.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "type", "question", *names])
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "retrieval_summary.json").write_text(
        json.dumps({"k": K, "questions": len(rows), **summary}, indent=2), encoding="utf-8")
    print("\nNatija -> results/retrieval_per_question.csv, results/retrieval_summary.json")


if __name__ == "__main__":
    main()
