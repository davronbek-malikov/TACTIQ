"""
GENERATION EVALUATION (RAGAS): RAG yozgan javob qanchalik yaxshi?

Nima uchun kerak?
    Retrieval to'g'ri chunk topdi. Lekin LLM ulardan to'g'ri javob yozdimi?
    Javobni to'g'ri javob bilan solishtirish oddiy kod bilan bo'lmaydi: "Mbappé 8 gol urdi" va
    "Kylian Mbappé scored eight goals" bir xil ma'no. Ma'noni judge LLM tushunadi.
    RAGAS judge LLM'ni to'g'ri savollar bilan chaqirib, har bir javobga 0-1 ball qo'yadi.

Foydasi:
    - Hallucination ko'rinadi (Faithfulness): javob chunk'larda yo'q narsani aytdimi?
    - Javob savolga mosmi (Answer Relevancy) va to'g'rimi (Answer Correctness)
    - "Javobi yo'q" savollarda RAG "bilmayman" dedimi, shu ham tekshiriladi (LLM'siz)

3 ta metrika:
    faithfulness        javob chunk'larga asoslanganmi?      (answer + contexts)
    answer_relevancy    javob savolga mosmi?                 (question + answer)
    answer_correctness  javob to'g'ri javobga mosmi?          (answer + reference_answer)

Muqobil: DeepEval kutubxonasi ham xuddi shu metrikalarni hisoblaydi (pytest testi ko'rinishida PASS / FAIL).
Kodni sodda saqlash uchun faqat RAGAS ishlatamiz, PASS / FAIL ni 4-blok (threshold tekshiruvi) qiladi.

Natija:
    results/generation_per_question.csv   (har bir savol)
    results/generation_summary.json       (o'rtachalar: 4-blokda threshold bilan solishtiriladi)

Ishga tushirish:
    python Evaluation/Offline/03_metrics/generation/ragas_eval.py
    Judge javoblari keshlanadi (.ragas_cache/): qayta ishga tushirsangiz, tayyor ballar qayta hisoblanmaydi.
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

from openai import OpenAI
from ragas.cache import DiskCacheBackend
from ragas.embeddings import HuggingFaceEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerCorrectness, AnswerRelevancy, Faithfulness

HERE = Path(__file__).resolve().parent
OFFLINE = HERE.parents[1]
sys.path.insert(0, str(OFFLINE.parents[1] / "Retrieval_Generation"))
import rag_paths  # config/ ni import qilish uchun
from config.settings import get_settings  # .env ni yuklaydi (GEMINI_API_KEY)
from llm_generation import LLM_PROVIDERS

GOLDEN_FILE = OFFLINE / "01_golden_dataset" / "golden_dataset.json"     # to'g'ri javoblar
RAG_FILE = OFFLINE / "02_rag_pipeline" / "results" / "rag_results.json"  # RAG javoblari
RESULTS_DIR = HERE / "results"
# Judge: Gemini 3.1 Flash-Lite. Generator (gemini-3.5-flash-lite) dan boshqa model.
# Bepul limitlar: Groq gpt-oss-120b kuniga 100, gemini-3-flash-preview kuniga 20 ta so'rov. Bizga ~176 ta kerak.
JUDGE_LLM = "gemini"
JUDGE_MODEL = "gemini-3.1-flash-lite"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # RAG'dagi model (Answer Relevancy uchun)
REFUSAL_PHRASES = ["don't know", "do not know", "javob topilmadi"]  # RAG "bilmayman" degan belgilar
METRIC_NAMES = ["faithfulness", "answer_relevancy", "answer_correctness"]


def make_judge():
    """Judge LLM (temperature 0) + embedding model. Judge javoblari diskda keshlanadi."""
    get_settings()
    provider = LLM_PROVIDERS[JUDGE_LLM]
    client = OpenAI(base_url=provider["base_url"], api_key=os.environ[provider["key_env"]])
    # Kesh kaliti model nomini hisobga olmaydi, shuning uchun har bir judge'ga alohida papka.
    # max_tokens 4096: Gemini 3 "o'ylash" tokenlarini ham shu limitdan sarflaydi.
    llm = llm_factory(JUDGE_MODEL, client=client, temperature=0, max_tokens=4096,
                      cache=DiskCacheBackend(str(HERE / ".ragas_cache" / JUDGE_MODEL)))
    embeddings = HuggingFaceEmbeddings(model=EMBEDDING_MODEL)
    return {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(llm=llm, embeddings=embeddings),
        "answer_correctness": AnswerCorrectness(llm=llm, embeddings=embeddings),
    }


def score_with_retry(metric, **inputs) -> float:
    """Bepul limitga (429) tushsa, 30 s kutib qayta urinadi."""
    for attempt in range(4):
        try:
            return round(metric.score(**inputs).value, 3)
        except Exception as error:  # RAGAS 429 ni o'z xatosiga o'raydi, shuning uchun matnidan tanib olamiz
            if "429" not in str(error):
                raise
            if attempt == 3:
                raise SystemExit("Judge limiti tugadi. Keyinroq qayta ishga tushiring: tayyor ballar keshda saqlangan.")
            print("    429 limit: 30 s kutamiz...")
            time.sleep(30)


def is_refusal(answer: str) -> bool:
    return any(phrase in answer.lower() for phrase in REFUSAL_PHRASES)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    golden = {item["id"]: item for item in json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))}
    rag_results = json.loads(RAG_FILE.read_text(encoding="utf-8"))
    metrics = make_judge()
    print(f"Judge: {JUDGE_MODEL}, temperature 0\n")
    print(f"{'id':4} {'turi':11} {'faithful':>9} {'relevancy':>9} {'correct':>9}  izoh")

    rows = []
    for result in rag_results:
        item = golden[result["id"]]
        row = {"id": item["id"], "type": item["metadata"]["type"], "question": item["question"],
               "answer": result["answer"], "refused": int(is_refusal(result["answer"]))}

        # 1) Javobi yo'q savol: LLM judge kerak emas, faqat "bilmayman" dedimi?
        if row["type"] == "unanswerable":
            note = "to'g'ri: bilmayman dedi" if row["refused"] else "XATO: javobni o'ylab topdi"
            print(f"{row['id']:4} {row['type']:11} {'':>9} {'':>9} {'':>9}  {note}")
            rows.append(row)
            continue

        # 2) Javobi bor savol: 3 ta metrika
        q, a, ctx, ref = item["question"], result["answer"], result["contexts"], item["reference_answer"]
        row["faithfulness"] = score_with_retry(metrics["faithfulness"], user_input=q, response=a, retrieved_contexts=ctx)
        row["answer_relevancy"] = score_with_retry(metrics["answer_relevancy"], user_input=q, response=a)
        row["answer_correctness"] = score_with_retry(metrics["answer_correctness"], user_input=q, response=a, reference=ref)
        note = "XATO: javob bor edi, lekin bilmayman dedi" if row["refused"] else ""
        print(f"{row['id']:4} {row['type']:11} " + " ".join(f"{row[n]:>9.2f}" for n in METRIC_NAMES) + f"  {note}")
        rows.append(row)

    # 3) O'rtachalar
    answerable = [r for r in rows if r["type"] != "unanswerable"]
    unanswerable = [r for r in rows if r["type"] == "unanswerable"]
    summary = {n: round(sum(r[n] for r in answerable) / len(answerable), 3) for n in METRIC_NAMES}
    summary["refusal_accuracy"] = round(sum(r["refused"] for r in unanswerable) / len(unanswerable), 3)
    summary["wrong_refusals"] = sum(r["refused"] for r in answerable)  # javob bor edi, lekin "bilmayman"
    print("\n" + "-" * 50)
    print(f"{'O`RTACHA':16} " + " ".join(f"{summary[n]:>9.2f}" for n in METRIC_NAMES) + f"   ({len(answerable)} ta savol)")
    print(f"Javobi yo'q savollarda 'bilmayman' dedi: {summary['refusal_accuracy']:.0%} ({len(unanswerable)} ta)")
    print(f"Javobi bor savollarda nohaq 'bilmayman' dedi: {summary['wrong_refusals']} ta")

    # 4) Saqlash
    RESULTS_DIR.mkdir(exist_ok=True)
    with (RESULTS_DIR / "generation_per_question.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "type", "question", "answer", "refused", *METRIC_NAMES])
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "generation_summary.json").write_text(
        json.dumps({"judge": JUDGE_MODEL, "questions": len(answerable), **summary}, indent=2),
        encoding="utf-8")
    print("\nNatija -> results/generation_per_question.csv, results/generation_summary.json")


if __name__ == "__main__":
    main()
