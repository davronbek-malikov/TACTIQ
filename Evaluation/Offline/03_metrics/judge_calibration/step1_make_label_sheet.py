"""
STEP 1: inson baholashi uchun jadval (human_labels.csv) tayyorlash.

Nima uchun kerak?
    RAGAS ballarini LLM judge qo'ydi. Lekin judge ham xato qiladi: to'g'ri javobga past,
    noto'g'ri javobga yuqori ball berishi mumkin. Unga ishonishdan oldin bir marta inson bilan solishtiramiz.

Foydasi:
    Inson har bir javobni o'qib, 1 (to'g'ri) yoki 0 (noto'g'ri) qo'yadi. Har bir qatorda
    savol, to'g'ri javob va RAG javobi yonma-yon turadi, shuning uchun qaror tez qabul qilinadi.

Natija:
    human_labels.csv. human_label ustuni bo'sh: uni inson to'ldiradi (Excel'da ochsa bo'ladi).
    Fayl allaqachon bo'lsa, qayta yozilmaydi: inson qo'ygan baholar o'chib ketmasin.

Ishga tushirish:
    python Evaluation/Offline/03_metrics/judge_calibration/step1_make_label_sheet.py
"""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFLINE = HERE.parents[1]
GOLDEN_FILE = OFFLINE / "01_golden_dataset" / "golden_dataset.json"
JUDGE_FILE = OFFLINE / "03_metrics" / "generation" / "results" / "generation_per_question.csv"
LABEL_FILE = HERE / "human_labels.csv"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if LABEL_FILE.exists():
        print(f"{LABEL_FILE.name} allaqachon bor: inson baholari o'chmasligi uchun qayta yozilmadi.")
        return

    golden = {item["id"]: item for item in json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))}
    with JUDGE_FILE.open(encoding="utf-8-sig") as f:
        judged = [row for row in csv.DictReader(f) if row["type"] != "unanswerable"]

    with LABEL_FILE.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "question", "reference_answer", "rag_answer",
                         "judge_correctness", "human_label", "marked_by", "note"])
        for row in judged:
            writer.writerow([row["id"], row["question"], golden[row["id"]]["reference_answer"],
                             row["answer"], row["answer_correctness"], "", "", ""])
    print(f"{len(judged)} ta javob -> {LABEL_FILE.name}. Endi human_label ustuniga 1 yoki 0 qo'ying.")


if __name__ == "__main__":
    main()
