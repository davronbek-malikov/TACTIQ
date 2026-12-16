"""
STEP 2: judge bahosini inson bahosi bilan solishtirish.

Nima uchun kerak?
    Judge ishonchli bo'lsa, keyingi safar insonsiz, faqat judge bilan baholaymiz (tez va arzon).
    Ishonchsiz bo'lsa, RAGAS ballariga ehtiyot bo'lib qarash yoki judge'ni almashtirish kerak.

Foydasi:
    - Agreement: judge necha foiz holatda inson bilan bir xil qaror qildi
    - Cohen's kappa: tasodifiy moslikni chiqarib tashlagan agreement (0 = tasodif, 1 = to'liq mos)
    - Kelishmagan savollar: judge qayerda adashganini ko'rsatadi

Judge qarori: answer_correctness >= 0.7 bo'lsa "to'g'ri" (1), aks holda "noto'g'ri" (0).

Natija:
    results/calibration_summary.json

Ishga tushirish:
    python Evaluation/Offline/03_metrics/judge_calibration/step2_compare.py
"""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABEL_FILE = HERE / "human_labels.csv"
RESULTS_DIR = HERE / "results"
PASS_SCORE = 0.7  # judge balli shundan yuqori bo'lsa, javob "to'g'ri" hisoblanadi


def cohen_kappa(human: list[int], judge: list[int]) -> float:
    """kappa = (p_o - p_e) / (1 - p_e). p_o: haqiqiy moslik, p_e: tasodifan kutiladigan moslik."""
    n = len(human)
    p_o = sum(h == j for h, j in zip(human, judge)) / n
    p_yes = (sum(human) / n) * (sum(judge) / n)                   # ikkalasi ham tasodifan "1"
    p_no = (1 - sum(human) / n) * (1 - sum(judge) / n)            # ikkalasi ham tasodifan "0"
    p_e = p_yes + p_no
    return (p_o - p_e) / (1 - p_e)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    with LABEL_FILE.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if any(row["human_label"] not in ("0", "1") for row in rows):
        raise SystemExit("human_labels.csv da hamma qatorga 1 yoki 0 qo'yilmagan.")

    human = [int(row["human_label"]) for row in rows]
    judge = [int(float(row["judge_correctness"]) >= PASS_SCORE) for row in rows]

    # 1) Har bir savol
    print(f"{'id':4} {'judge':>6} {'judge qarori':>13} {'inson':>6}")
    for row, h, j in zip(rows, human, judge):
        mark = "" if h == j else "  <- kelishmadi"
        print(f"{row['id']:4} {float(row['judge_correctness']):>6.2f} {j:>13} {h:>6}{mark}")

    # 2) 2x2 jadval (confusion matrix)
    both_ok = sum(h == 1 and j == 1 for h, j in zip(human, judge))
    both_bad = sum(h == 0 and j == 0 for h, j in zip(human, judge))
    too_strict = sum(h == 1 and j == 0 for h, j in zip(human, judge))   # to'g'ri javobni rad etdi
    too_lenient = sum(h == 0 and j == 1 for h, j in zip(human, judge))  # xato javobni o'tkazib yubordi
    print(f"\n{'':22} inson: to'g'ri   inson: noto'g'ri")
    print(f"{'judge: to`g`ri':22} {both_ok:>13} {too_lenient:>17}")
    print(f"{'judge: noto`g`ri':22} {too_strict:>13} {both_bad:>17}")

    # 3) Umumiy ko'rsatkichlar
    agreement = (both_ok + both_bad) / len(rows)
    kappa = cohen_kappa(human, judge)
    print(f"\nAgreement: {agreement:.0%}   Cohen's kappa: {kappa:.2f}")
    print(f"Judge juda qattiq (to'g'ri javobni rad etdi): {too_strict} ta")
    print(f"Judge juda yumshoq (xato javobni o'tkazdi):   {too_lenient} ta")

    print("\nKelishmagan savollar:")
    for row, h, j in zip(rows, human, judge):
        if h != j:
            print(f"  {row['id']}: judge {float(row['judge_correctness']):.2f}, inson {h}. {row['note']}")

    RESULTS_DIR.mkdir(exist_ok=True)
    summary = {"questions": len(rows), "pass_score": PASS_SCORE, "agreement": round(agreement, 3),
               "cohen_kappa": round(kappa, 3), "judge_too_strict": too_strict, "judge_too_lenient": too_lenient}
    (RESULTS_DIR / "calibration_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nNatija -> results/calibration_summary.json")


if __name__ == "__main__":
    main()
