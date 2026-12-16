"""
RAG PIPELINE: golden dataset'dagi har bir savolni RAG'ga berish.

Nima uchun kerak?
    Imtihon savollari tayyor (golden dataset). Endi RAG ularga javob berishi kerak.
    Har bir savol uchun RAG nimani topgani va nima javob bergani saqlanadi.

Foydasi:
    - RAG bir marta ishlaydi, natija faylga saqlanadi: metrikalarni qayta-qayta
      hisoblaganda RAG'ni (va pullik LLM'ni) qayta chaqirish shart emas
    - Retrieval va generation natijasi alohida saqlanadi: keyin ular alohida baholanadi
    - Har bir javobning vaqti (latency) ham yoziladi

Bu yerda hech narsa BAHOLANMAYDI, faqat yig'iladi. Baholash 3-blokda (03_metrics/).

Natija:
    results/rag_results.json

Ishga tushirish:
    python Evaluation/Offline/02_rag_pipeline/run_rag.py
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # Evaluation/
import rag_adapter
from llm_generation import get_model_name

GOLDEN_FILE = HERE.parent / "01_golden_dataset" / "golden_dataset.json"  # 1-blok natijasi
RESULTS_FILE = HERE / "results" / "rag_results.json"
RETRIEVE_K = 10  # retrieval uchun ko'proq olamiz: keyin @1, @3, @5, @10 ni hisoblash mumkin
ANSWER_K = 5     # LLM'ga beriladigan chunk soni (min_score=0.3 dan o'tganlari)
PAUSE_S = 5      # savollar orasidagi pauza: Gemini bepul limiti minutiga ~15 so'rov


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    golden = json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))
    print(f"Generator: {rag_adapter.GENERATOR_LLM} ({get_model_name(rag_adapter.GENERATOR_LLM)}), "
          f"retrieve K={RETRIEVE_K}, answer K={ANSWER_K}\n")
    print(f"{'id':4} {'turi':12} {'ms':>6} {'chunk':>5}  javob")

    results = []
    for item in golden:
        # 1) Retrieval: RAG qaysi chunk'larni topdi (tartibi bilan)
        retrieved = rag_adapter.retrieve(item["question"], k=RETRIEVE_K)

        # 2) To'liq RAG: chunk'lar + LLM javobi (RAG pipeline bilan bir xil)
        rag = rag_adapter.answer(item["question"], k=ANSWER_K)

        results.append({
            "id": item["id"],
            "question": item["question"],
            "type": item["metadata"]["type"],
            "retrieved": [{"chunk_id": c["chunk_id"], "score": c["score"], "source_path": c["source_path"]}
                          for c in retrieved],
            "answer": rag["answer"],
            "contexts": rag["contexts"],          # LLM'ga berilgan chunk matnlari
            "latency_ms": rag["latency_ms"],      # to'liq javob vaqti (retrieve + LLM)
        })
        print(f"{item['id']:4} {item['metadata']['type']:12} {rag['latency_ms']:>6.0f} {len(rag['contexts']):>5}  "
              f"{' '.join(rag['answer'].split())[:70]}")
        time.sleep(PAUSE_S)  # bepul LLM limitidan oshmaslik uchun (latency'ga kirmaydi)

    RESULTS_FILE.parent.mkdir(exist_ok=True)
    RESULTS_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    latencies = sorted(r["latency_ms"] for r in results)
    print(f"\n{len(results)} ta savol -> results/{RESULTS_FILE.name}")
    print(f"Latency: o'rtacha {sum(latencies) / len(latencies):.0f} ms, eng sekin {latencies[-1]:.0f} ms")
    rag_adapter.close()


if __name__ == "__main__":
    main()
