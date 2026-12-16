"""
RAG ADAPTER: evaluation bilan RAG o'rtasidagi ko'prik.

Nima uchun kerak?
    RAG'ni imtihon qilish uchun unga savol berib, javob olishimiz kerak.
    Lekin RAG kodiga tegsak, uni buzib qo'yishimiz mumkin.
    Shuning uchun hamma evaluation skriptlari RAG'ni faqat shu fayl orqali chaqiradi.

Foydasi:
    - RAG kodi o'zgarmaydi: aynan foydalanuvchi ishlatadigan RAG tekshiriladi
    - Hamma skript RAG'ni bir xil chaqiradi: natijalar adolatli solishtiriladi
    - Keyin biror narsa qo'shsak (masalan reranker), faqat shu fayl o'zgaradi

Nima beradi:
    retrieve()  -> savolga eng o'xshash chunk'lar      (qidiruv)
    generate()  -> chunk'lar asosida javob             (LLM)
    answer()    -> qidiruv + javob birga               (to'liq RAG)

Sinab ko'rish:
    python Evaluation/rag_adapter.py
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Retrieval_Generation"))
import rag_paths  # config/, Indexing va RAG bosqichlarini import qilish uchun

from config.settings import get_settings                     # .env ni ham yuklaydi
from embedding_model import EmbeddingModel
from vector_database import create_qdrant_client
from query_embedding import embed_question                   # 02-bosqich
from similarity_search import similarity_search              # 03-bosqich
from top_k_retrieval import RetrievedChunk                   # 04-bosqich
from prompt_construction import build_messages               # 05-bosqich
from llm_generation import generate_answer, get_model_name   # 06-bosqich
from rag_pipeline import NO_ANSWER
from openai import RateLimitError                            # 429: so'rovlar limiti

# Generator (baholanadigan LLM) doim bir xil, zaxira LLM yo'q: aks holda natijalarni solishtirib bo'lmaydi.
GENERATOR_LLM = os.getenv("EVAL_GENERATOR_LLM", "gemini")
JUDGE_LLM = os.getenv("EVAL_JUDGE_LLM", "groq")  # kuchliroq model: golden dataset yozadi, javoblarni baholaydi
MIN_SCORE = 0.3  # RAG pipeline'dagi (04-bosqich) chegara: undan past bo'lsa RAG "javob yo'q" deydi

_settings = get_settings()
_model = None
_client = None


def _connect():
    """Embedding model va Qdrant bir marta ochiladi, keyin har bir savol uchun qayta ishlatiladi."""
    global _model, _client
    if _client is None:
        _model = EmbeddingModel(_settings.embedding_model_name)
        _client = create_qdrant_client(_settings.qdrant_url, _settings.qdrant_api_key, _settings.qdrant_local_path)
    return _model, _client


def retrieve(question: str, k: int = 5) -> list[dict]:
    """Qdrant'dan toza Top-K (min_score filtrisiz): retrieval metrikalar uchun asl tartib kerak."""
    model, client = _connect()
    points = similarity_search(client, _settings.qdrant_collection, embed_question(question, model), limit=k)
    return [
        {
            "chunk_id": str(point.id),
            "text": point.payload["chunk_text"],
            "score": round(point.score, 4),       # cosine similarity
            "source": point.payload["source"],    # fayl nomi
            "source_path": point.payload.get("source_path") or point.payload["source"],  # turnir/papka bilan
            "page": point.payload.get("page"),
        }
        for point in points
    ]


def all_chunks() -> list[dict]:
    """Collection'dagi barcha chunk'lar (golden dataset yasash uchun)."""
    _, client = _connect()
    chunks, offset = [], None
    while True:  # Qdrant'dan 1000 tadan o'qiymiz
        points, offset = client.scroll(_settings.qdrant_collection, limit=1000, offset=offset, with_payload=True)
        for point in points:
            p = point.payload
            chunks.append({"chunk_id": str(point.id), "text": p["chunk_text"], "source": p["source"],
                           "source_path": p.get("source_path") or p["source"], "page": p.get("page"),
                           "chunk_index": p.get("chunk_index")})
        if offset is None:  # boshqa chunk qolmadi
            return chunks


_waited_s = 0.0  # 429 limit sabab kutilgan vaqt (latency'dan ayiriladi)


def generate(question: str, contexts: list[dict]) -> str:
    """RAG pipeline bilan bir xil prompt (05-bosqich) va LLM chaqiruvi (06-bosqich)."""
    global _waited_s
    chunks = [RetrievedChunk(c["text"], c["source"], c["page"], c["score"]) for c in contexts]
    messages = build_messages(question, chunks)
    for attempt in range(5):
        try:
            return generate_answer(messages, GENERATOR_LLM)
        except RateLimitError:  # bepul limit (minutiga N so'rov): kutib, xuddi shu model bilan qayta urinamiz
            if attempt == 4:
                raise
            print("    429 limit: 30 s kutamiz...")
            time.sleep(30)
            _waited_s += 30


def answer(question: str, k: int = 5) -> dict:
    """To'liq RAG, RagPipeline.ask() kabi: zaif chunk'lar tashlanadi, chunk qolmasa LLM chaqirilmaydi."""
    start, waited_before = time.perf_counter(), _waited_s
    contexts = [c for c in retrieve(question, k) if c["score"] >= MIN_SCORE]
    text = generate(question, contexts) if contexts else NO_ANSWER
    elapsed_s = time.perf_counter() - start - (_waited_s - waited_before)  # kutish vaqtisiz
    return {
        "question": question,
        "answer": text,
        "contexts": [c["text"] for c in contexts],
        "chunk_ids": [c["chunk_id"] for c in contexts],
        "latency_ms": round(elapsed_s * 1000, 1),  # javob qancha vaqt oldi
    }


def close() -> None:
    """Qdrant ulanishini yopadi (keyingi chaqiruvda qaytadan ochiladi)."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    question = "What are the weaknesses of a low block?"
    print(f"Generator: {GENERATOR_LLM} ({get_model_name(GENERATOR_LLM)})\n")

    print(f"retrieve('{question}', k=5):")
    for c in retrieve(question):
        print(f"  {c['score']:.3f}  {c['chunk_id'][:8]}  {c['source']}")

    result = answer(question)
    print(f"\nanswer():  {result['latency_ms']} ms, {len(result['contexts'])} ta chunk ishlatildi")
    print(result["answer"])
    close()
