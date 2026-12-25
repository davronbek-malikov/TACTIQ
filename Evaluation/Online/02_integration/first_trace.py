"""
FIRST TRACE: TACTIQ'ga 1 ta savol berib, birinchi trace'ni Phoenix'da ko'rish.

Nima uchun kerak?
    Backend'ni o'zgartirishdan oldin ulanish ishlayotganini tekshirish uchun.
    Bitta savol, bitta trace: Phoenix UI'da `tactiq` project'i paydo bo'lishi kerak.

Foydasi:
    - Integration'ning eng qisqa sinovi: UI, backend, frontend kerak emas
    - Savol to'liq RAG'dan o'tadi (retrieve -> prompt -> LLM), xuddi real so'rovdagidek
    - Muammo bo'lsa (Phoenix o'chiq, kalit yo'q), aynan qaysi qadamda ekani darhol ko'rinadi

Natija:
    Terminalda javob, Phoenix UI'da (http://localhost:6006 -> tactiq) 1 ta yangi trace.

Ishga tushirish:
    python Evaluation/Online/02_integration/first_trace.py
    python Evaluation/Online/02_integration/first_trace.py "What are the weaknesses of a low block?"
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # Evaluation/ (rag_adapter)

import rag_adapter  # noqa: E402  .env shu yerda yuklanadi (config.settings orqali)
from phoenix_tracing import setup_tracing  # noqa: E402

DEFAULT_QUESTION = "What are the weaknesses of a low block?"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    question = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_QUESTION

    if not setup_tracing():  # 1) Phoenix'ga ulanish: RAG chaqirilishidan OLDIN
        sys.exit("Tracing yoqilmadi: 01_setup_phoenix checklist'ini tekshiring")

    result = rag_adapter.answer(question)  # 2) Oddiy RAG chaqiruvi: kod o'zgarmagan, trace avtomatik
    rag_adapter.close()

    print(f"\nSavol : {question}")
    print(f"Javob : {result['answer'][:300]}")
    print(f"Chunk : {len(result['contexts'])} ta, {result['latency_ms']} ms")
    print("\nPhoenix UI: http://localhost:6006 -> 'tactiq' project'ini oching")
    # batch=True: trace'lar dastur tugayotganda avtomatik yuboriladi (TracerProvider shutdown_on_exit)


if __name__ == "__main__":
    main()
