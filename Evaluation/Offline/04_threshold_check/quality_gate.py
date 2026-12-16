"""
QUALITY GATE: metrikalar chegaradan o'tdimi? PASS yoki FAIL.

Nima uchun kerak?
    Metrikalarni hisobladik, lekin "0.84 yaxshimi?" degan savolga raqamning o'zi javob bermaydi.
    Jamoa oldindan chegara kelishib oladi (thresholds.yaml). Bu skript natijalarni shu chegaralar
    bilan solishtiradi va aniq qaror beradi: RAG'ni deploy qilsa bo'ladimi yoki yo'q.

Foydasi:
    - Qaror avtomatik va bir xil: "menimcha yaxshi" degan taxmin yo'q
    - Kodni o'zgartirgandan keyin RAG yomonlashsa (masalan chunk size, prompt), darrov ushlanadi
    - Exit code qaytaradi: PASS = 0, FAIL = 1. CI (5-blok) shu kod bo'yicha deploy'ni to'xtatadi

Natija:
    Terminalda har bir metrika: natija, chegara, PASS / FAIL
    results/gate_report.json

Ishga tushirish:
    python Evaluation/Offline/04_threshold_check/quality_gate.py
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
METRICS = HERE.parent / "03_metrics"
SUMMARY_FILES = {
    "retrieval": METRICS / "retrieval" / "results" / "retrieval_summary.json",
    "generation": METRICS / "generation" / "results" / "generation_summary.json",
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    thresholds = yaml.safe_load((HERE / "thresholds.yaml").read_text(encoding="utf-8"))

    checks = []
    print(f"{'blok':11} {'metrika':20} {'natija':>7} {'chegara':>8}  qaror")
    for block, limits in thresholds.items():
        summary = json.loads(SUMMARY_FILES[block].read_text(encoding="utf-8"))
        for metric, limit in limits.items():
            value = summary[metric]
            passed = value >= limit
            checks.append({"block": block, "metric": metric, "value": value, "threshold": limit, "passed": passed})
            print(f"{block:11} {metric:20} {value:>7.3f} {limit:>8.2f}  {'PASS ✅' if passed else 'FAIL ❌'}")

    failed = [c for c in checks if not c["passed"]]
    gate_passed = not failed
    print("\n" + "=" * 50)
    if gate_passed:
        print(f"QUALITY GATE: PASS ✅  ({len(checks)}/{len(checks)} metrika chegaradan o'tdi). Deploy qilsa bo'ladi.")
    else:
        print(f"QUALITY GATE: FAIL ❌  ({len(failed)} ta metrika chegaradan past). Deploy to'xtatiladi:")
        for c in failed:
            print(f"  - {c['metric']}: {c['value']:.3f} < {c['threshold']}")

    (HERE / "results").mkdir(exist_ok=True)
    report = {"time": datetime.now().isoformat(timespec="seconds"), "passed": gate_passed, "checks": checks}
    (HERE / "results" / "gate_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nNatija -> results/gate_report.json")
    return 0 if gate_passed else 1


if __name__ == "__main__":
    sys.exit(main())
