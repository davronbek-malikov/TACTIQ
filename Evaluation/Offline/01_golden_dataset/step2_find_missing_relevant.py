"""
STEP 2: har bir savolga javob beradigan BOSHQA chunk'larni topish.

Nima uchun kerak?
    Bitta fakt ko'p joyda yozilgan bo'ladi. Masalan, "Messi 7 gol urdi"
    Messi profilida ham, Argentina profilida ham bor.
    Faqat savol yozilgan chunk'ni saqlasak, RAG ikkinchisini topganda ham
    "xato" deb hisoblanadi va Recall nohaq past chiqadi.

Foydasi:
    - Har bir savol uchun retriever topgan Top-10 chunk bitta jadvalda ko'rinadi
    - LLM oldindan "bu chunk ham javob beradi" deb taklif qiladi: inson tezroq tekshiradi
    - Yakuniy qarorni inson qabul qiladi (relevant ustuni: 1 yoki 0)

Natija:
    review.csv  (Excel'da ochib, relevant ustunini tekshirasiz)

Ishga tushirish:
    python Evaluation/Offline/01_golden_dataset/step2_find_missing_relevant.py
"""

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # Evaluation/
import rag_adapter
from llm_generation import generate_answer

DRAFT_FILE = HERE / "golden_dataset_draft.json"
REVIEW_FILE = HERE / "review.csv"
TOP_N = 10

# LLM'ga buyruq (inglizcha qoladi: model uchun)
PROMPT = """Question: {question}
Reference answer: {answer}

Below are numbered texts. Which texts contain information needed for the reference answer?
A text counts only if it states at least one fact of the reference answer.
Return ONLY JSON: {{"relevant": [numbers]}}

{texts}"""


def llm_relevant(item: dict, chunks: list[dict]) -> set[int]:
    """LLM'ning taklifi: qaysi chunk'lar (1..10) javobdagi faktni aytadi."""
    texts = "\n\n".join(f"[{i}] {c['text']}" for i, c in enumerate(chunks, start=1))
    prompt = PROMPT.format(question=item["question"], answer=item["reference_answer"], texts=texts)
    reply = generate_answer([{"role": "user", "content": prompt}], rag_adapter.JUDGE_LLM)
    return set(json.loads(re.search(r"\{.*\}", reply, re.DOTALL).group())["relevant"])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    dataset = json.loads(DRAFT_FILE.read_text(encoding="utf-8"))
    chunk_by_id = {c["chunk_id"]: c for c in rag_adapter.all_chunks()}

    rows = []
    for item in dataset:
        if item["metadata"]["type"] == "unanswerable":  # chunk'i yo'q, tekshiradigan narsa yo'q
            continue
        known = set(item["relevant_chunk_ids"])  # savol yozilgan chunk'lar
        retrieved = rag_adapter.retrieve(item["question"], k=TOP_N)
        suggested = llm_relevant(item, retrieved)

        # Top-10 ning har biri = bitta qator
        for rank, c in enumerate(retrieved, start=1):
            marked_by = "source" if c["chunk_id"] in known else "llm" if rank in suggested else ""
            rows.append([item["id"], item["question"], item["question_uz"], item["reference_answer"], rank,
                         c["score"], c["source"], c["chunk_id"], c["text"], marked_by, int(bool(marked_by))])

        # Retriever topa olmagan manba chunk'lar ham ko'rinib tursin (rank = "-")
        missed = known - {c["chunk_id"] for c in retrieved}
        for chunk_id in missed:
            c = chunk_by_id[chunk_id]
            rows.append([item["id"], item["question"], item["question_uz"], item["reference_answer"], "-", "",
                         c["source"], chunk_id, c["text"], "source", 1])

        print(f"{item['id']}  Top-{TOP_N} tayyor   {item['question'][:70]}")

    with REVIEW_FILE.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel é, ô ni to'g'ri ko'rsatadi
        writer = csv.writer(f)
        writer.writerow(["id", "question", "question_uz", "reference_answer", "rank", "score", "source", "chunk_id",
                         "chunk_text", "marked_by", "relevant"])
        for row in rows:
            row[8] = " ".join(row[8].split())[:600]  # bir qatorga, Excel'da o'qish oson bo'lsin
            writer.writerow(row)

    print(f"\n{len(rows)} qator -> {REVIEW_FILE.name}")
    print("Keyingi ish: review.csv ni oching, 'relevant' ustunini tekshiring (1 = chunk javobni aytadi).")
    rag_adapter.close()


if __name__ == "__main__":
    main()
