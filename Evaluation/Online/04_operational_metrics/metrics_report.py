"""
OPERATIONAL METRICS: Phoenix'dagi trace'lardan tizim sog'lig'i hisoboti.

Nima uchun kerak?
    3-bosqichda har bir savol trace bo'lib yozildi. Bitta trace'ni ko'rish oson, lekin
    "oxirgi 24 soatda tizim qanday ishladi?" degan savolga javob berish uchun ko'p trace'ni
    jamlash kerak. Bu skript shuni qiladi: tezlik, barqarorlik, narx, retrieval, yuklama.

    Javob SIFATINI o'lchamaydi (to'g'rimi, to'qilmaganmi): bu 5-bosqich (Online Evals).

Foydasi:
    - Muammoni foydalanuvchi shikoyat qilmasdan oldin ko'rasiz: xatolar, sekinlik, "javob yo'q"
    - Average emas, P50 / P95 / P99: sekin javob olgan foydalanuvchilar yashirinmaydi
    - Qaysi qadam sekin ekani ko'rinadi (odatda 06 LLM)
    - LLM chaqirilmaydi, hech qanday to'lov yo'q: faqat mavjud trace'lar o'qiladi

Natija:
    Terminalda 5 bo'limli jadval va results/metrics_<sana>.json

Ishga tushirish:
    python Evaluation/Online/04_operational_metrics/metrics_report.py            # oxirgi 24 soat
    python Evaluation/Online/04_operational_metrics/metrics_report.py --hours 1  # oxirgi 1 soat
"""

import argparse
import json
import os
import statistics
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))  # loyiha ildizi: config/
from config.settings import PROJECT_ROOT  # noqa: E402,F401  .env shu yerda yuklanadi

ENDPOINT = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006").rstrip("/")
PROJECT = os.getenv("PHOENIX_PROJECT_NAME", "tactiq")
ROOT_SPAN = "TACTIQ investigate"  # 3-bosqichdagi root span: 1 ta savol = 1 ta trace
STEPS = ["01 User Question", "02 Query Embedding", "03 Similarity Search",
         "04 Top-k Retrieval", "05 Prompt Construction", "06 LLM Generation"]
RESULTS_DIR = HERE / "results"


# ---------- Phoenix'dan o'qish ----------

def get_json(url: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def fetch_spans(start: datetime) -> list[dict]:
    """Project'ning `start` dan keyingi barcha span'lari (REST API, sahifalab)."""
    spans, cursor = [], None
    while True:
        params = {"limit": 1000, "start_time": start.isoformat()}
        if cursor:
            params["cursor"] = cursor
        page = get_json(f"{ENDPOINT}/v1/projects/{PROJECT}/spans?{urllib.parse.urlencode(params)}")
        spans += page["data"]
        cursor = page.get("next_cursor")
        if not cursor:
            return spans


def fetch_cost(trace_ids: list[str]) -> float:
    """Narx (USD): Phoenix uni model nomi va tokenlardan o'zi hisoblaydi (GraphQL).
    Faqat bizning savollarimiz (TACTIQ investigate trace'lari) qo'shiladi."""
    total = 0.0
    for i in range(0, len(trace_ids), 50):  # 50 tadan: bitta so'rovda bir nechta trace
        fields = " ".join(f't{n}: trace(traceId: "{tid}") {{ costSummary {{ total {{ cost }} }} }}'
                          for n, tid in enumerate(trace_ids[i:i + 50]))
        result = get_json(f"{ENDPOINT}/graphql", {"query": f"{{ projects(first: 100) {{ edges {{ node {{ name {fields} }} }} }} }}"})
        for edge in result["data"]["projects"]["edges"]:
            if edge["node"]["name"] == PROJECT:
                total += sum((t["costSummary"]["total"]["cost"] or 0.0)
                             for key, t in edge["node"].items() if key != "name" and t)
    return total


# ---------- Hisoblash ----------

def duration_ms(span: dict) -> float:
    start = datetime.fromisoformat(span["start_time"])
    end = datetime.fromisoformat(span["end_time"])
    return (end - start).total_seconds() * 1000


def percentile(values: list[float], p: float) -> float:
    """P50 / P95 / P99: qiymatlarning p foizi shundan kichik yoki teng."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(p / 100 * len(ordered)) - 1))
    return ordered[index]


def share(part: int, total: int) -> float:
    return round(100 * part / total, 1) if total else 0.0


def root_spans(spans: list[dict]) -> list[dict]:
    """Har bir savolning root span'i. Eski (2-bosqich) ChatCompletion trace'lari hisobga kirmaydi."""
    return [s for s in spans if s["name"] == ROOT_SPAN and not s.get("parent_id")]


def compute(spans: list[dict], cost_usd: float, hours: float) -> dict:
    by_trace = defaultdict(list)
    for span in spans:
        by_trace[span["context"]["trace_id"]].append(span)
    roots = root_spans(spans)
    total = len(roots)

    latencies, errors, error_types = [], 0, Counter()
    no_answer, fallback, providers = 0, 0, Counter()
    top_scores, selected, step_ms = [], [], defaultdict(list)
    prompt_tokens = completion_tokens = 0
    per_hour = Counter()

    for root in roots:
        a = root["attributes"]
        latencies.append(duration_ms(root))
        per_hour[root["start_time"][:13]] += 1  # "2026-12-25T05"

        if root.get("status_code") == "ERROR":  # xato bilan tugagan savol
            errors += 1
            error_types[(root.get("status_message") or "Unknown").split(":")[0]] += 1
        elif a.get("tactiq.answered") is False:  # xato yo'q, lekin mos chunk topilmadi
            no_answer += 1

        used, requested = a.get("tactiq.llm_used"), a.get("metadata.llm_requested")
        if used and requested and used != requested:  # zaxira LLM javob bergan
            fallback += 1

        for span in by_trace[root["context"]["trace_id"]]:
            name, attrs = span["name"], span["attributes"]
            if name in STEPS:
                step_ms[name].append(duration_ms(span))
            if name == "03 Similarity Search" and "retrieval.documents.0.document.score" in attrs:
                top_scores.append(attrs["retrieval.documents.0.document.score"])
            if name == "04 Top-k Retrieval":
                selected.append(attrs.get("tactiq.selected_chunks", 0))
            if span.get("span_kind") == "LLM":  # avtomatik LLM span'i (2-bosqich)
                prompt_tokens += attrs.get("llm.token_count.prompt", 0)
                completion_tokens += attrs.get("llm.token_count.completion", 0)
                providers[attrs.get("llm.provider") or attrs.get("llm.model_name", "?")] += 1

    return {
        "period_hours": hours,
        "requests": total,
        "performance": {
            "latency_ms_avg": round(statistics.mean(latencies), 1) if latencies else 0,
            "latency_ms_p50": round(percentile(latencies, 50), 1),
            "latency_ms_p95": round(percentile(latencies, 95), 1),
            "latency_ms_p99": round(percentile(latencies, 99), 1),
            "step_ms_avg": {s: round(statistics.mean(step_ms[s]), 1) for s in STEPS if step_ms[s]},
        },
        "reliability": {
            "error_rate_pct": share(errors, total),
            "errors": errors,
            "error_types": dict(error_types),
            "fallback_rate_pct": share(fallback, total),
        },
        "cost": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "tokens_per_request": round((prompt_tokens + completion_tokens) / total) if total else 0,
            "total_usd": round(cost_usd, 6),
            "usd_per_request": round(cost_usd / total, 6) if total else 0,
            "llm_calls_by_provider": dict(providers),
        },
        "retrieval": {
            "no_answer_rate_pct": share(no_answer, total),
            "top_score_avg": round(statistics.mean(top_scores), 3) if top_scores else None,
            "selected_chunks_avg": round(statistics.mean(selected), 2) if selected else None,
        },
        "traffic": {
            "requests_per_hour_max": max(per_hour.values()) if per_hour else 0,
            "busiest_hour_utc": per_hour.most_common(1)[0][0] + ":00" if per_hour else None,
        },
    }


# ---------- Chiqarish ----------

def print_report(m: dict) -> None:
    p, r, c, rt, t = m["performance"], m["reliability"], m["cost"], m["retrieval"], m["traffic"]
    print(f"\nTACTIQ operational metrics: oxirgi {m['period_hours']} soat, {m['requests']} ta savol")
    print(f"Phoenix: {ENDPOINT}  project: {PROJECT}\n")

    print("TEZLIK (Performance)")
    print(f"  Latency  avg {p['latency_ms_avg']} ms | P50 {p['latency_ms_p50']} ms | "
          f"P95 {p['latency_ms_p95']} ms | P99 {p['latency_ms_p99']} ms")
    for step, ms in p["step_ms_avg"].items():
        print(f"    {step:24} {ms:8.1f} ms")

    print("\nBARQARORLIK (Reliability)")
    print(f"  Error rate     {r['error_rate_pct']}%  ({r['errors']} ta)  {r['error_types'] or ''}")
    print(f"  Fallback rate  {r['fallback_rate_pct']}%  (asosiy LLM ishlamay, zaxira javob bergan)")

    print("\nNARX (Cost)")
    print(f"  Tokenlar       prompt {c['prompt_tokens']} | javob {c['completion_tokens']} | "
          f"~{c['tokens_per_request']} / savol")
    print(f"  Narx           jami ${c['total_usd']:.4f} | ${c['usd_per_request']:.5f} / savol "
          f"(1000 savol = ${c['usd_per_request'] * 1000:.2f})")
    print(f"  LLM chaqiruvlari  {c['llm_calls_by_provider']}")

    print("\nRETRIEVAL")
    print(f"  No-answer rate      {rt['no_answer_rate_pct']}%  (mos chunk topilmadi)")
    print(f"  Top score (avg)     {rt['top_score_avg']}  (chegara: 0.3)")
    print(f"  Tanlangan chunk     {rt['selected_chunks_avg']} ta / savol")

    print("\nYUKLAMA (Traffic)")
    print(f"  Eng band soat       {t['busiest_hour_utc']} UTC, {t['requests_per_hour_max']} ta savol")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=24, help="oxirgi necha soat (default 24)")
    args = parser.parse_args()

    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=args.hours)
    try:
        spans = fetch_spans(start)
        cost_usd = fetch_cost([s["context"]["trace_id"] for s in root_spans(spans)])
    except OSError as error:  # Phoenix o'chiq yoki manzil noto'g'ri
        sys.exit(f"Phoenix'ga ulanib bo'lmadi ({ENDPOINT}): {error}\n'docker start phoenix' ni tekshiring")

    metrics = compute(spans, cost_usd, args.hours)
    if not metrics["requests"]:
        sys.exit(f"Oxirgi {args.hours} soatda '{ROOT_SPAN}' trace'lari yo'q: TACTIQ UI'da savol bering")

    print_report(metrics)
    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"metrics_{end:%Y%m%d_%H%M}.json"
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaqlandi: {out.relative_to(HERE.parents[2])}")


if __name__ == "__main__":
    main()
