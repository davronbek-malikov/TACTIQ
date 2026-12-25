"""
USER FEEDBACK: foydalanuvchining 👍 / 👎 bahosini o'sha savolning trace'iga yozish.

Nima uchun kerak?
    5-bosqichda javobni judge LLM baholadi. U javob chunk'larga mosmi, shuni ko'radi, lekin
    foydalanuvchiga aslida nima kerak bo'lganini bilmaydi. Buni faqat foydalanuvchining o'zi aytadi.
    Misol: "Low block'ga qarshi qanday o'ynash kerak?" Javob to'g'ri, lekin amaliy maslahat yo'q: 👎.

Foydasi:
    - Haqiqiy inson fikri, qo'shimcha LLM chaqiruvi va to'lov yo'q
    - Judge bahosi bilan yonma-yon turadi: judge yuqori, odam 👎 bo'lsa, judge ko'rmagan muammo bor
    - 👎 olgan savollar 8-bosqichda (Feedback Loop) golden dataset'ga nomzod bo'ladi

Natija:
    Phoenix'da savolning Annotations panelida `user_feedback` (HUMAN): 👍 = 1, 👎 = 0, sabab va izoh

Ishga tushirish:
    Alohida ishga tushirilmaydi. UI'dagi tugma -> POST /api/feedback -> shu fayl:
        save_feedback(trace_id, "down", reason="incomplete", comment="...")
"""

import json
import os
import time
import urllib.request

from opentelemetry import trace

NAME = "user_feedback"
IDENTIFIER = "ui"  # bitta trace = bitta baho: fikr o'zgarsa, eski baho yangilanadi


def current_trace_id(span) -> str | None:
    """Savolning trace ID'si: UI bahoni shu ID bilan qaytaradi. Tracing o'chiq bo'lsa, None."""
    context = span.get_span_context()
    return trace.format_trace_id(context.trace_id) if context.is_valid else None


def build_annotation(rating: str, reason: str | None = None, comment: str = "") -> dict:
    """👍 / 👎 -> Phoenix annotation shakli."""
    comment = comment.strip()
    return {
        "name": NAME,
        "annotator_kind": "HUMAN",  # 5-bosqichda "LLM" edi: Phoenix ikkalasini ajratib ko'rsatadi
        "identifier": IDENTIFIER,
        "result": {"score": 1 if rating == "up" else 0, "label": rating,
                   "explanation": ": ".join(filter(None, [reason, comment])) or None},
        "metadata": {"reason": reason},
    }


def call_phoenix(path: str, body: dict | None = None) -> dict:
    endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006").rstrip("/")
    request = urllib.request.Request(endpoint + path, data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read())


def find_root_span(trace_id: str) -> str:
    """Savolning asosiy span'i (`TACTIQ investigate`). Phoenix trace'ni hali yozayotgan bo'lsa, qisqa kutadi."""
    project = os.getenv("PHOENIX_PROJECT_NAME", "tactiq")
    for _ in range(5):
        spans = call_phoenix(f"/v1/projects/{project}/spans?trace_id={trace_id}&parent_id=null&limit=1")["data"]
        if spans:
            return spans[0]["context"]["span_id"]
        time.sleep(0.5)
    raise LookupError("Bu savolning trace'i Phoenix'da topilmadi")


def save_feedback(trace_id: str, rating: str, reason: str | None = None, comment: str = "") -> None:
    """Bahoni Phoenix'ga yozadi. Trace topilmasa LookupError, Phoenix o'chiq bo'lsa OSError."""
    # Trace'lar fonda, to'plab yuboriladi: foydalanuvchi tez bossa, trace hali Phoenix'ga yetmagan bo'lishi mumkin
    provider = trace.get_tracer_provider()
    if hasattr(provider, "force_flush"):
        provider.force_flush(3000)

    annotation = build_annotation(rating, reason, comment)
    # Ikki joyga: span -> "Annotations" paneli (sabab va izoh bilan), trace -> tepadagi o'rtacha ball
    call_phoenix("/v1/span_annotations?sync=true", {"data": [{**annotation, "span_id": find_root_span(trace_id)}]})
    call_phoenix("/v1/trace_annotations?sync=true", {"data": [{**annotation, "trace_id": trace_id}]})
