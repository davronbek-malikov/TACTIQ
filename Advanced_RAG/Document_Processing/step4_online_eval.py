"""
4-QADAM: ONLINE EVALUATION. Savollar UI ishlatadigan yo'l bilan beriladi, trace'lar Phoenix'da baholanadi.

Nima uchun kerak?
    Offline'da tayyor to'g'ri javob bor edi. Online'da u yo'q: judge savol, chunk'lar va javobni solishtiradi.

Foydasi:
    - Har bir variant Phoenix'da alohida project: tactiq_naive va tactiq_advanced (asosiy `tactiq` aralashmaydi)
    - Tezlik ham taqqoslanadi

Eslatma: savollarni skript beradi, ular real foydalanuvchilarniki emas.

Natija:
    results/online_<collection>.json va Phoenix (http://localhost:6006)

Ishga tushirish (asosiy .venv):
    python Advanced_RAG/Document_Processing/step4_online_eval.py
"""

import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ONLINE = ROOT / "Evaluation" / "Online"
COLLECTIONS = ["tactiq_naive", "tactiq_advanced"]


def run_one(collection: str) -> None:
    """Bitta variant: savol berish -> trace'larni o'qish -> judge bilan baholash."""
    sys.path[:0] = [str(ROOT / "UI" / "backend"), str(ONLINE / "02_integration"), str(ONLINE / "05_online_evals")]
    from phoenix_tracing import setup_tracing
    import investigate                       # UI backend'ning o'z kodi
    import online_evals
    from metrics_report import duration_ms
    from opentelemetry import trace
    from schemas import InvestigateRequest

    if not setup_tracing():
        sys.exit("Phoenix tracing yoqilmadi: PHOENIX_COLLECTOR_ENDPOINT ni tekshiring")
    start = datetime.now(timezone.utc)
    answers = []
    for item in json.loads((HERE / "golden_questions.json").read_text(encoding="utf-8")):
        response = investigate.run(InvestigateRequest(question=item["question"], llm="gemini", collection=collection))
        answers.append({"id": item["id"], "llm": response.llm, "answer": response.answer, "error": response.error})
        time.sleep(5)                        # bepul LLM limiti
    trace.get_tracer_provider().force_flush()
    time.sleep(3)

    spans = online_evals.fetch_spans(start)
    provider = online_evals.LLM_PROVIDERS["gemini"]
    client = online_evals.OpenAI(base_url=provider["base_url"], api_key=os.environ[provider["key_env"]], timeout=60)
    scores = []
    for case in online_evals.collect_cases(spans):
        scores.append(online_evals.evaluate(client, case))
        time.sleep(4)
    good = [s for s in scores if isinstance(s, dict)]        # xato bergan savol matn bo'lib qaytadi
    summary = {"savollar": len(answers), "baholandi": len(good)}
    for metric in online_evals.METRICS:
        values = [s[metric][0] for s in good if metric in s]
        summary[metric] = round(statistics.mean(values), 3) if values else None
    latencies = [duration_ms(s) for s in online_evals.root_spans(spans)]
    summary["latency_ms_p50"] = round(statistics.median(latencies))
    result = {"summary": summary, "answers": answers, "judge_errors": [s for s in scores if isinstance(s, str)]}
    (HERE / "results" / f"online_{collection}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        return run_one(sys.argv[1])
    (HERE / "results").mkdir(exist_ok=True)
    for collection in COLLECTIONS:           # alohida jarayon: Phoenix project nomi boshida bir marta o'qiladi
        subprocess.run([sys.executable, __file__, collection], check=True,
                       env={**os.environ, "PHOENIX_PROJECT_NAME": collection})
    naive, advanced = [json.loads((HERE / "results" / f"online_{c}.json").read_text(encoding="utf-8"))["summary"]
                       for c in COLLECTIONS]
    print(f"\n{'':24}{'Naive':>10}{'Advanced':>10}")
    for name in naive:
        print(f"{name:24}{naive[name]!s:>10}{advanced[name]!s:>10}")


if __name__ == "__main__":
    main()
