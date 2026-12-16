"""
DEPLOY YOKI TO'XTATISH: quality gate qaroriga qarab RAG'ni chiqaramiz yoki to'xtatamiz.

Nima uchun kerak?
    Quality gate (4-blok) faqat "PASS" yoki "FAIL" deydi. Kimdir shu qarorga amal qilishi kerak:
    PASS bo'lsa yangi versiya foydalanuvchiga chiqadi, FAIL bo'lsa eski versiya qoladi.
    Bu qadamni inson emas, skript qiladi: shoshilib "keyin tuzataman" deb yomon versiyani chiqarib bo'lmaydi.

Foydasi:
    - Regression test: yangi natija oldingi release bilan solishtiriladi. Metrika chegaradan o'tsa ham,
      oldingisidan 0.05 dan ko'proq tushib ketgan bo'lsa, bu regression: deploy to'xtatiladi
    - PASS: release yozuvi yaratiladi (qaysi metrikalar bilan chiqdi, qachon)
    - FAIL: deploy bajarilmaydi, nima qilish kerakligi aytiladi
    - Exit code: PASS = 0, FAIL = 1. GitHub Actions (.github/workflows/offline_eval.yml) xuddi shu mantiqni ishlatadi

Natija:
    PASS bo'lsa: results/last_release.json
    FAIL bo'lsa: hech narsa o'zgarmaydi, oxirgi yaxshi release qoladi

Ishga tushirish:
    python Evaluation/Offline/05_deploy_or_stop/deploy_or_stop.py
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE_DIR = HERE.parent / "04_threshold_check"
RELEASE_FILE = HERE / "results" / "last_release.json"
MAX_DROP = 0.05  # oldingi release'dan shuncha ko'p tushsa = regression


def regression_check(report: dict) -> list[str]:
    """Yangi metrikalarni oxirgi release bilan solishtiradi. Tushib ketgan metrikalar ro'yxatini qaytaradi."""
    if not RELEASE_FILE.exists():
        print("   Oldingi release yo'q: bu birinchi release, solishtirish o'tkazib yuborildi.")
        return []
    old = json.loads(RELEASE_FILE.read_text(encoding="utf-8"))["metrics"]
    regressions = []
    print(f"   {'metrika':20} {'oldingi':>8} {'yangi':>7} {'farq':>7}")
    for c in report["checks"]:
        before, now = old.get(c["metric"]), c["value"]
        if before is None:
            continue
        diff = now - before
        mark = "  <- regression" if diff < -MAX_DROP else ""
        print(f"   {c['metric']:20} {before:>8.3f} {now:>7.3f} {diff:>+7.3f}{mark}")
        if mark:
            regressions.append(c["metric"])
    return regressions


def deploy(report: dict) -> None:
    """Haqiqiy loyihada bu yerda server yangilanadi (Docker image, Railway, Vercel...).
    Darsda deploy'ni release yozuvi bilan ko'rsatamiz."""
    release = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "gate_time": report["time"],
        "metrics": {c["metric"]: c["value"] for c in report["checks"]},
    }
    (HERE / "results").mkdir(exist_ok=True)
    RELEASE_FILE.write_text(json.dumps(release, indent=2), encoding="utf-8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print("1) Quality gate ishga tushdi...\n")
    gate = subprocess.run([sys.executable, str(GATE_DIR / "quality_gate.py")])
    report = json.loads((GATE_DIR / "results" / "gate_report.json").read_text(encoding="utf-8"))

    print("\n2) Regression test (oxirgi release bilan solishtirish):")
    regressions = regression_check(report)

    print("\n3) Qaror:")
    if regressions:
        print(f"   STOP ⛔  Regression: {', '.join(regressions)} oldingi release'dan {MAX_DROP} dan ko'p tushdi.")
        print("   Chegaradan o'tgan bo'lsa ham, RAG avvalgisidan yomonlashdi. Deploy bajarilmadi.")
        return 1
    if gate.returncode == 0:
        deploy(report)
        print("   DEPLOY ✅  Yangi versiya chiqarildi -> results/last_release.json")
        return 0

    print("   STOP ⛔  Deploy bajarilmadi, foydalanuvchida oxirgi yaxshi versiya qoladi.")
    print("   Nima qilish kerak:")
    print("   - FAIL bo'lgan metrikaning eng yomon savollarini ko'ring (03_metrics/*/results/)")
    print("   - retrieval past bo'lsa: chunk size, embedding, reranker (06_improvement_reranker)")
    print("   - generation past bo'lsa: prompt, LLM, kontekst soni (ANSWER_K)")
    print("   - tuzatgandan keyin 02 -> 03 -> 04 ni qayta ishga tushiring")
    return 1


if __name__ == "__main__":
    sys.exit(main())
