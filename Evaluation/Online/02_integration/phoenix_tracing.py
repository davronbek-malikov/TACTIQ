"""
PHOENIX TRACING: TACTIQ'ni Phoenix'ga ulash (bitta funksiya).

Nima uchun kerak?
    TACTIQ'ga savol berilganda nima bo'lganini (prompt, javob, model, token, vaqt)
    Phoenix UI'da ko'rish uchun. Bu online monitoring'ning birinchi qadami.

Foydasi:
    - TACTIQ'ning barcha LLM chaqiruvlari (Qwen/Ollama, Groq, Gemini) bitta `openai` client orqali
      o'tadi. Shuning uchun auto-instrumentation hammasini AVTOMATIK yozadi: RAG kodi o'zgarmaydi
    - Ulanish kodi bitta joyda: backend ham, demo skript ham shu funksiyani chaqiradi
    - Phoenix sozlanmagan bo'lsa (.env'da manzil yo'q yoki kutubxona o'rnatilmagan), TACTIQ
      odatdagidek ishlayveradi: tracing shunchaki o'chiq bo'ladi

Natija:
    Phoenix UI'da (http://localhost:6006) `tactiq` project'i va har bir LLM chaqiruvi uchun trace.

Ishga tushirish:
    Alohida ishga tushirilmaydi, boshqa koddan chaqiriladi:
        from phoenix_tracing import setup_tracing
        setup_tracing()
    Tekshirish uchun: python Evaluation/Online/02_integration/first_trace.py
"""

import os

DEFAULT_PROJECT = "tactiq"


def setup_tracing(project_name: str | None = None) -> bool:
    """Phoenix tracing'ni yoqadi. Yoqilsa True, o'chiq qolsa False qaytaradi.

    Sozlamalar .env'dan o'qiladi (01_setup_phoenix, 11-qadam):
        PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006   # trace'lar shu manzilga boradi
        PHOENIX_PROJECT_NAME=tactiq                        # Phoenix'dagi project nomi
    """
    endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT")
    if not endpoint:  # .env'da manzil yo'q: tracing o'chiq, TACTIQ odatdagidek ishlaydi
        print("[phoenix] PHOENIX_COLLECTOR_ENDPOINT yo'q: tracing o'chiq")
        return False

    try:
        from phoenix.otel import register  # pip install arize-phoenix-otel
    except ImportError:
        print("[phoenix] arize-phoenix-otel o'rnatilmagan: tracing o'chiq")
        return False

    project = project_name or os.getenv("PHOENIX_PROJECT_NAME", DEFAULT_PROJECT)
    register(
        project_name=project,  # Phoenix UI'dagi papka nomi
        protocol="http/protobuf",  # HTTP orqali :6006/v1/traces ga. Aks holda gRPC (:4317) tanlanishi mumkin,
                                   # lekin Docker'da faqat 6006 ochilgan
        auto_instrument=True,  # o'rnatilgan instrumentor'larni (openinference-instrumentation-openai) yoqadi
        batch=True,            # trace'lar fonda, to'plab yuboriladi: javob tezligiga ta'sir qilmaydi
        verbose=False,         # ishga tushishda uzun jadval chiqarmaydi
    )
    print(f"[phoenix] tracing yoqildi: {endpoint} (project: {project})")
    return True
