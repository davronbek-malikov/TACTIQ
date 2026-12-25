"""
RAG SPANS: TACTIQ'ning har bir RAG qadamini Phoenix'da alohida span qilib ko'rsatish.

Nima uchun kerak?
    2-bosqichda (auto-instrumentation) faqat LLM chaqiruvi ko'rinadi. Qaysi chunk'lar topilgani,
    ularning score'i, retrieval vaqti va chunk topilmagan savollar ko'rinmaydi.
    Bu modul butun savolni bitta daraxtga aylantiradi:

        TACTIQ investigate                CHAIN      (savol -> javob, rejim, LLM)
         ├── 01 User Question             CHAIN
         ├── 02 Query Embedding           EMBEDDING  (model, vektor o'lchami)
         ├── 03 Similarity Search         RETRIEVER  (Qdrant topgan chunk'lar + score)
         ├── 04 Top-k Retrieval           CHAIN      (min_score'dan o'tganlari)
         ├── 05 Prompt Construction       CHAIN
         └── 06 LLM Generation            CHAIN
              └── ChatCompletion          LLM        (avtomatik, 2-bosqich)

Foydasi:
    - Bitta savol = bitta trace: fallback ishlasa ham ikkala LLM chaqiruvi bitta daraxtda
    - RETRIEVER span'ida chunk'lar jadval bo'lib ko'rinadi: matn, score, manba
    - Javob yomon bo'lsa, aybdor qadam darhol ko'rinadi: retrieval'mi yoki LLM'mi
    - Tracing o'chiq bo'lsa (Phoenix sozlanmagan), span'lar hech narsa qilmaydi: TACTIQ ishlayveradi

Natija:
    Phoenix UI (http://localhost:6006 -> tactiq): har bir savol uchun qadamlar daraxti.

Ishga tushirish:
    Alohida ishga tushirilmaydi. UI/backend/investigate.py chaqiradi:
        with rag_spans.investigation(request) as root:  ...butun savol...
        with rag_spans.step("03") as span:              ...bitta qadam...
"""

import json
from contextlib import contextmanager

from openinference.semconv.trace import (  # OpenInference: Phoenix tushunadigan atribut nomlari
    DocumentAttributes,
    OpenInferenceSpanKindValues,
    SpanAttributes,
)
from opentelemetry import trace  # register() chaqirilmagan bo'lsa, tracer hech narsa qilmaydi (no-op)
from opentelemetry.trace import Status, StatusCode

tracer = trace.get_tracer("tactiq.rag")

KIND = SpanAttributes.OPENINFERENCE_SPAN_KIND
SPAN_KINDS = {  # qadam -> Phoenix'dagi turi (UI'da har biri o'z belgisi bilan ko'rinadi)
    "01": OpenInferenceSpanKindValues.CHAIN,
    "02": OpenInferenceSpanKindValues.EMBEDDING,
    "03": OpenInferenceSpanKindValues.RETRIEVER,
    "04": OpenInferenceSpanKindValues.CHAIN,
    "05": OpenInferenceSpanKindValues.CHAIN,
    "06": OpenInferenceSpanKindValues.CHAIN,  # ichidagi LLM span'ini auto-instrumentation qo'shadi
}
STEP_NAMES = {
    "01": "01 User Question", "02": "02 Query Embedding", "03": "03 Similarity Search",
    "04": "04 Top-k Retrieval", "05": "05 Prompt Construction", "06": "06 LLM Generation",
}


@contextmanager
def investigation(request):
    """Butun savol uchun asosiy (root) span. Qadamlar span'lari shuning ichida ochiladi."""
    with tracer.start_as_current_span("TACTIQ investigate") as span:
        span.set_attribute(KIND, OpenInferenceSpanKindValues.CHAIN.value)
        span.set_attribute(SpanAttributes.INPUT_VALUE, request.question)
        span.set_attribute(SpanAttributes.METADATA, json.dumps({
            "mode": request.mode,          # rag yoki llm_only
            "llm_requested": request.llm,  # foydalanuvchi tanlagan LLM
            "k": request.k,
            "collection": request.collection,
            "filters": {"document_ids": request.document_ids, "file_types": request.file_types,
                        "topics": request.topics, "languages": request.languages},
        }, ensure_ascii=False))
        yield span


def finish(span, response) -> None:
    """Asosiy span'ga natija: javob, javob berildimi, qaysi LLM javob berdi, nechta manba."""
    span.set_attribute(SpanAttributes.OUTPUT_VALUE, response.answer or response.error or "")
    span.set_attribute("tactiq.answered", response.answered)      # False: mos chunk yo'q yoki xato
    span.set_attribute("tactiq.llm_used", response.llm)           # fallback bo'lsa, tanlangandan farq qiladi
    span.set_attribute("tactiq.model", response.model or "")
    span.set_attribute("tactiq.evidence_count", len(response.evidence))
    if response.error:  # Phoenix UI'da trace qizil bo'lib ko'rinadi
        span.set_status(Status(StatusCode.ERROR, response.error))


@contextmanager
def step(step_id: str):
    """Bitta RAG qadami uchun span. Qadam xato bersa, span'da xato va qadam nomi qoladi."""
    with tracer.start_as_current_span(STEP_NAMES[step_id]) as span:
        span.set_attribute(KIND, SPAN_KINDS[step_id].value)
        yield span


def describe(span, step_id: str, result, embedding_model: str = "") -> None:
    """Qadam natijasini span'ga yozadi: har bir qadam uchun eng foydali ma'lumot."""
    if step_id == "01":    # tozalangan savol
        span.set_attribute(SpanAttributes.OUTPUT_VALUE, result)
    elif step_id == "02":  # vektorning o'zi juda katta: faqat model va o'lchami
        span.set_attribute(SpanAttributes.EMBEDDING_MODEL_NAME, embedding_model)
        span.set_attribute("embedding.dimension", len(result))
    elif step_id == "03":  # Qdrant topgan barcha nomzod chunk'lar (score bo'yicha tartiblangan)
        prefix = SpanAttributes.RETRIEVAL_DOCUMENTS
        for i, point in enumerate(result):
            payload = point.payload or {}
            span.set_attribute(f"{prefix}.{i}.{DocumentAttributes.DOCUMENT_ID}", str(point.id))
            span.set_attribute(f"{prefix}.{i}.{DocumentAttributes.DOCUMENT_CONTENT}", payload.get("chunk_text", ""))
            span.set_attribute(f"{prefix}.{i}.{DocumentAttributes.DOCUMENT_SCORE}", float(point.score))
            span.set_attribute(f"{prefix}.{i}.{DocumentAttributes.DOCUMENT_METADATA}", json.dumps({
                k: payload.get(k) for k in ("source", "page", "chunk_index", "topic", "document_type")
            }, ensure_ascii=False))
    elif step_id == "04":  # min_score va k'dan o'tganlari: LLM'ga aynan shular boradi
        span.set_attribute(SpanAttributes.OUTPUT_VALUE, json.dumps(
            [{"source": c.source, "page": c.page, "score": round(c.score, 4)} for c in result], ensure_ascii=False))
        span.set_attribute("tactiq.selected_chunks", len(result))
    elif step_id == "05":  # LLM'ga yuboriladigan xabarlar soni (to'liq prompt LLM span'ida ko'rinadi)
        span.set_attribute("tactiq.message_count", len(result))
    elif step_id == "06":  # (javob, qaysi LLM javob berdi)
        answer, used = result
        span.set_attribute(SpanAttributes.OUTPUT_VALUE, answer)
        span.set_attribute("tactiq.llm_used", used)
