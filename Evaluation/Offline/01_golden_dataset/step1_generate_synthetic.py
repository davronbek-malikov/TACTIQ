"""
STEP 1: savol va to'g'ri javob yozish.

Nima uchun kerak?
    RAG'ni imtihon qilish uchun savollar va ularning to'g'ri javoblari kerak.
    Bizda faqat hujjatlar bor, tayyor savol-javob yo'q.
    Shuning uchun Qdrant'dagi chunk'larni LLM'ga beramiz va u savol + javob yozadi.

Foydasi:
    - Tez: 22 ta savol bir necha daqiqada tayyor
    - Javob qaysi chunk'da ekani avtomatik ma'lum (savol shu chunk'dan yozilgan)
    - 3 ta "javobi yo'q" savol qo'lda qo'shiladi: RAG "bilmayman" deya oladimi?

Natija:
    golden_dataset_draft.json  (keyin inson tekshiradi va tuzatadi)

Ishga tushirish:
    python Evaluation/Offline/01_golden_dataset/step1_generate_synthetic.py
    Diqqat: qayta ishga tushirsangiz, qo'lda qilingan tuzatishlar o'chadi.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # Evaluation/
import rag_adapter
from llm_generation import generate_answer, get_model_name

DRAFT_FILE = HERE / "golden_dataset_draft.json"

# Har bir savol qaysi chunk'dan yoziladi: "fayl nomi#n" = o'sha faylning n-chunk'i.
# Tasodifiy emas: chunk'larning 98% statistika, tasodifan olsak faqat statistika savollari chiqadi.
PLAN = [
    # --- taktika (sample_docs) ---
    ("simple", ["low_block.txt#0"]),
    ("simple", ["build_up_play.md#0"]),
    ("simple", ["build_up_play.md#2"]),
    ("simple", ["high_pressing.docx#0"]),
    ("simple", ["counterpressing.pdf#0"]),
    ("simple", ["defensive_transitions.md#1"]),
    ("multi_hop", ["counterpressing.pdf#0", "defensive_transitions.md#0"]),
    ("multi_hop", ["high_pressing.docx#0", "build_up_play.md#1"]),
    ("comparison", ["low_block.txt#0", "high_pressing.docx#0"]),
    # --- futbol statistikasi (StatsBomb, Wyscout, SkillCorner) ---
    ("simple", ["fifa_world_cup_2022/matches/2022-12-18_argentina_vs_france.md#0"]),
    ("simple", ["fifa_world_cup_2022/leaderboards.md#0"]),
    ("simple", ["uefa_euro_2024/matches/2024-07-14_spain_vs_england.md#0"]),
    ("simple", ["african_cup_of_nations_2023/matches/2024-02-11_nigeria#0"]),
    ("simple", ["premier_league_2017_2018/league_table.md#0"]),
    ("simple", ["1_bundesliga_2023_2024/teams/bayer_leverkusen.md#0"]),
    ("simple", ["fifa_world_cup_2022/players/lionel_andr#0"]),
    ("simple", ["a_league_2024_2025/teams/melbourne_victory#0"]),
    ("multi_hop", ["fifa_world_cup_2022/matches/2022-12-18_argentina_vs_france.md#0",
                   "fifa_world_cup_2022/teams/argentina.md#0"]),
    ("multi_hop", ["fifa_world_cup_2022/players/lionel_andr#0", "copa_america_2024/players/lionel_andr#0"]),
    ("comparison", ["fifa_world_cup_2018/matches/2018-07-15_france_vs_croatia.md#0",
                    "fifa_world_cup_2022/matches/2022-12-18_argentina_vs_france.md#0"]),
    ("comparison", ["uefa_euro_2024/leaderboards.md#0", "fifa_world_cup_2022/leaderboards.md#0"]),
    ("comparison", ["a_league_2024_2025/teams/brisbane_roar#0", "a_league_2024_2025/teams/auckland_fc#0"]),
]

# Qo'lda yozilgan: javobi hujjatlarda YO'Q, RAG "bilmayman" deyishi kerak.
# Mavzu bazada bor, lekin aynan shu fakt yo'q (masalan, 2025 bor, 2024 yo'q).
UNANSWERABLE = [  # (savol, savol_uz)
    ("Who won the Uzbekistan Super League 2024?", "2024-yilgi O'zbekiston Superligasida kim chempion bo'ldi?"),
    ("Who won the 2026 FIFA World Cup?", "2026-yilgi Jahon chempionatida kim g'olib bo'ldi?"),
    ("What transfer fee did Real Madrid pay for Kylian Mbappé?",
     "Real Madrid Kilian Mbappe uchun qancha transfer summasi to'lagan?"),
]
NO_ANSWER_REFERENCE = "The documents do not contain this information."
NO_ANSWER_REFERENCE_UZ = "Hujjatlarda bu ma'lumot yo'q."

DIFFICULTY = {"simple": "easy", "comparison": "medium", "multi_hop": "hard"}

# LLM'ga buyruq (inglizcha qoladi: model uchun)
INSTRUCTIONS = {
    "simple": "Write ONE question that can be answered from this single text.",
    "multi_hop": "Write ONE question that needs facts from BOTH texts to answer (one text alone is not enough).",
    "comparison": "Write ONE question that compares something described in the two texts.",
}

# Savol hammaga tushunarli bo'lsin: foydalanuvchi chunk'ni ko'rmaydi,
# shuning uchun savolning o'zida turnir / mavsum / o'yin / jamoa nomi bo'lishi shart.
PROMPT = """You create test questions for a football RAG system.
{instruction}
Rules:
- Simple and clear: one short sentence (max 20 words), everyday words, ask about a key fact or idea.
- Self-contained: name the competition, season, match or team explicitly. The user does not see the text.
  Never write "the text", "the document", "this season", "the final" without saying which one.
- The question must have one clear answer that is fully contained in the text(s).
- reference_answer: 1-2 sentences, only facts from the text(s), exact names and numbers.
- question_uz, reference_answer_uz: the same in Uzbek (Latin script); keep names, numbers and
  football terms such as low block, pressing, xG in English.
Return ONLY JSON: {{"question": "...", "reference_answer": "...", "question_uz": "...", "reference_answer_uz": "..."}}

{texts}"""


def pick_chunk(chunks_by_file: dict, selector: str) -> dict:
    """'low_block.txt#0' -> nomida 'low_block.txt' bor faylning 0-chunk'i."""
    part, n = selector.rsplit("#", 1)
    files = [path for path in chunks_by_file if part in path]
    assert len(files) == 1, f"'{part}' faqat bitta faylga mos kelishi kerak, topildi: {files}"
    return chunks_by_file[files[0]][int(n)]


def ask_llm(qtype: str, chunks: list[dict]) -> dict:
    """Chunk'larni LLM'ga beradi, javobidan JSON'ni ajratib oladi."""
    texts = "\n\n".join(f"Text {i}:\n{c['text']}" for i, c in enumerate(chunks, start=1))
    prompt = PROMPT.format(instruction=INSTRUCTIONS[qtype], texts=texts)
    reply = generate_answer([{"role": "user", "content": prompt}], rag_adapter.JUDGE_LLM)
    return json.loads(re.search(r"\{.*\}", reply, re.DOTALL).group())  # ```json bo'lsa ham ishlaydi


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"LLM: {rag_adapter.JUDGE_LLM} ({get_model_name(rag_adapter.JUDGE_LLM)})\n")

    # Qdrant'dagi barcha chunk'lar, fayl bo'yicha guruhlangan
    chunks_by_file = {}
    for chunk in rag_adapter.all_chunks():
        chunks_by_file.setdefault(chunk["source_path"], []).append(chunk)
    for chunks in chunks_by_file.values():  # fayl ichida o'qish tartibida
        chunks.sort(key=lambda c: (str(c["page"]), int(c["chunk_index"] or 0)))

    # 1) LLM savol yozadigan savollar
    dataset = []
    for qtype, selectors in PLAN:
        chunks = [pick_chunk(chunks_by_file, s) for s in selectors]
        qa = ask_llm(qtype, chunks)
        dataset.append({
            "id": f"q{len(dataset) + 1:02d}",
            "question": qa["question"],                  # inglizcha: RAG'ga beriladi (MiniLM faqat inglizcha)
            "question_uz": qa["question_uz"],            # o'zbekcha: o'qish uchun
            "reference_answer": qa["reference_answer"],
            "reference_answer_uz": qa["reference_answer_uz"],
            "relevant_chunk_ids": [c["chunk_id"] for c in chunks],
            "metadata": {"type": qtype, "difficulty": DIFFICULTY[qtype], "sources": [c["source"] for c in chunks]},
        })
        print(f"{dataset[-1]['id']} [{qtype}] {qa['question']}\n      {qa['question_uz']}")

    # 2) Javobi yo'q savollar
    for question, question_uz in UNANSWERABLE:
        dataset.append({
            "id": f"q{len(dataset) + 1:02d}",
            "question": question,
            "question_uz": question_uz,
            "reference_answer": NO_ANSWER_REFERENCE,
            "reference_answer_uz": NO_ANSWER_REFERENCE_UZ,
            "relevant_chunk_ids": [],
            "metadata": {"type": "unanswerable", "difficulty": "medium", "sources": []},
        })
        print(f"{dataset[-1]['id']} [unanswerable] {question}\n      {question_uz}")

    DRAFT_FILE.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(dataset)} ta savol -> {DRAFT_FILE.name}")
    rag_adapter.close()


if __name__ == "__main__":
    main()
