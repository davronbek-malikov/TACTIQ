"""
STEP 3: yakuniy golden dataset'ni yasash.

Nima uchun kerak?
    Savol va javob bir faylda (draft), to'g'ri chunk'lar esa boshqa faylda (review.csv).
    Metrikalar uchun hammasi BITTA faylda bo'lishi kerak.

Foydasi:
    - Inson tasdiqlagan chunk'lar olinadi (LLM taklifi emas)
    - Bitta toza fayl: keyingi barcha bloklar faqat shuni o'qiydi
    - Fayl muzlatiladi: har safar bir xil "imtihon" bilan o'lchaymiz

Qayerdan nima olinadi:
    golden_dataset_draft.json (step1)  ->  savol, to'g'ri javob, o'zbekchasi, savol turi
    review.csv (step2 + inson)         ->  relevant = 1 bo'lgan chunk_id'lar va fayl nomlari

Natija:
    golden_dataset.json

Ishga tushirish:
    python Evaluation/Offline/01_golden_dataset/step3_build_golden.py
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT_FILE = HERE / "golden_dataset_draft.json"   # step1 natijasi
REVIEW_FILE = HERE / "review.csv"                 # step2 natijasi (inson tekshirgan)
GOLDEN_FILE = HERE / "golden_dataset.json"        # yakuniy natija


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    # 1) step1 dan: savollar va reference javoblar
    dataset = json.loads(DRAFT_FILE.read_text(encoding="utf-8"))

    # 2) step2 dan: inson relevant = 1 deb belgilagan chunk'lar (savol id -> [(chunk_id, fayl)])
    relevant = {}
    with REVIEW_FILE.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["relevant"].strip() == "1":
                relevant.setdefault(row["id"], []).append((row["chunk_id"], row["source"]))

    # 3) Birlashtirish: draft'dagi relevant_chunk_ids o'rniga inson tasdiqlagan ro'yxat
    for item in dataset:
        if item["metadata"]["type"] == "unanswerable":  # javobi yo'q savollarda chunk bo'lmaydi: []
            continue
        pairs = list(dict.fromkeys(relevant.get(item["id"], [])))  # takrorlarsiz
        assert pairs, f"{item['id']}: birorta ham relevant chunk belgilanmagan"
        item["relevant_chunk_ids"] = [chunk_id for chunk_id, _ in pairs]
        item["metadata"]["sources"] = [source for _, source in pairs]  # chunk'lar qaysi fayldan

    GOLDEN_FILE.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(dataset)} ta savol -> {GOLDEN_FILE.name}")
    print("Savol turlari:", dict(Counter(i["metadata"]["type"] for i in dataset)))


if __name__ == "__main__":
    main()
