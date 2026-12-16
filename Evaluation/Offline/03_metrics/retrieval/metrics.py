"""
RETRIEVAL METRIKALAR: 5 ta formula, oddiy Python'da (kutubxonasiz, LLM'siz).

Nima uchun kerak?
    RAG javobi yaxshi bo'lishi uchun avval to'g'ri chunk TOPILISHI kerak.
    Bu metrikalar faqat qidiruvni o'lchaydi: to'g'ri chunk Top-K ichidami va nechanchi o'rinda?

Foydasi:
    - Har bir formula 2-3 qator: darsda ekranda tushuntirish oson
    - LLM kerak emas: tez, bepul, har safar bir xil natija
    - Xato qidiruvdami yoki LLM'dami, shuni ajratib beradi

Har bir funksiya ikkita narsa oladi:
    retrieved = RAG topgan chunk_id'lar, tartibi bilan  (1-o'rin, 2-o'rin, ...)
    relevant  = golden dataset'dagi to'g'ri chunk_id'lar

Sinab ko'rish (qo'lda hisoblangan misol):
    python Evaluation/Offline/03_metrics/retrieval/metrics.py
"""

import math


def hit_rate(retrieved: list, relevant: set, k: int) -> float:
    """Top-K ichida kamida BITTA to'g'ri chunk bormi? Ha = 1, yo'q = 0."""
    return 1.0 if any(c in relevant for c in retrieved[:k]) else 0.0


def precision_at_k(retrieved: list, relevant: set, k: int) -> float:
    """Top-K dagi chunk'larning qancha qismi to'g'ri?   to'g'ri topilganlar / K"""
    found = sum(1 for c in retrieved[:k] if c in relevant)
    return found / k


def recall_at_k(retrieved: list, relevant: set, k: int) -> float:
    """To'g'ri chunk'larning qancha qismi topildi?   to'g'ri topilganlar / jami to'g'rilar"""
    found = sum(1 for c in retrieved[:k] if c in relevant)
    return found / len(relevant)


def reciprocal_rank(retrieved: list, relevant: set, k: int) -> float:
    """Birinchi to'g'ri chunk nechanchi o'rinda?   1-o'rin = 1, 2-o'rin = 1/2, 3-o'rin = 1/3 ...
    Barcha savollar bo'yicha o'rtachasi = MRR (Mean Reciprocal Rank)."""
    for rank, c in enumerate(retrieved[:k], start=1):
        if c in relevant:
            return 1 / rank
    return 0.0


def ndcg_at_k(retrieved: list, relevant: set, k: int) -> float:
    """To'g'ri chunk'lar qanchalik YUQORIDA turibdi? (1 = ideal tartib)
    DCG  = har bir to'g'ri chunk uchun 1 / log2(o'rin + 1)   (pastda turgani kamroq ball oladi)
    IDCG = eng yaxshi holat: hamma to'g'ri chunk'lar eng tepada
    nDCG = DCG / IDCG"""
    dcg = sum(1 / math.log2(rank + 1) for rank, c in enumerate(retrieved[:k], start=1) if c in relevant)
    ideal_hits = min(len(relevant), k)
    idcg = sum(1 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg


if __name__ == "__main__":
    # Misol: 2 ta to'g'ri chunk (A, B). RAG topgan tartib: X, A, Y, Z, B  (A 2-o'rinda, B 5-o'rinda)
    retrieved, relevant, k = ["X", "A", "Y", "Z", "B"], {"A", "B"}, 5
    print("RAG topgan tartib:", retrieved, "  to'g'rilari:", sorted(relevant), f"  K={k}\n")
    print(f"Hit Rate@5  = {hit_rate(retrieved, relevant, k):.2f}   (kamida bittasi bor)")
    print(f"Precision@5 = {precision_at_k(retrieved, relevant, k):.2f}   (5 tadan 2 tasi to'g'ri)")
    print(f"Recall@5    = {recall_at_k(retrieved, relevant, k):.2f}   (2 ta to'g'ridan 2 tasi topildi)")
    print(f"RR          = {reciprocal_rank(retrieved, relevant, k):.2f}   (birinchi to'g'ri 2-o'rinda: 1/2)")
    print(f"nDCG@5      = {ndcg_at_k(retrieved, relevant, k):.2f}   (to'g'rilari tepada emas: 1 dan past)")
