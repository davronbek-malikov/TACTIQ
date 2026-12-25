"""
investigate — Retrieval & Generation'ning 7 bosqichini ishga tushiradi va har bir bosqich vaqtini qaytaradi.

Bosqich funksiyalari Retrieval_Generation papkasidan olinadi (qayta yozilmagan).
UI'dagi progress faqat HAQIQATDA bajarilgan bosqichlarni ko'rsatadi.
"""

import sys   # sys.path — Phoenix span'lari moduli (Evaluation/Online/03_tracing) uchun
import time  # time.perf_counter() — har bir bosqich vaqti (ms)

from qdrant_client.models import FieldCondition, Filter, MatchAny  # UI filter: "topic IN [...]"

from user_question import prepare_question                 # 01
from query_embedding import embed_question                  # 02
from similarity_search import similarity_search             # 03
from top_k_retrieval import select_top_k                    # 04
from prompt_construction import build_messages              # 05
from llm_generation import generate_answer_with_fallback, get_model_name  # 06 (+ zaxira LLM)
from rag_pipeline import NO_ANSWER                          # 07 (mos chunk yo'q bo'lganda)

import core
import documents
from schemas import Evidence, InvestigateRequest, InvestigateResponse, Step

# Online monitoring, 3-bosqich: har bir RAG qadami Phoenix'da alohida span (Evaluation/Online/03_tracing).
# Tracing o'chiq bo'lsa, span'lar hech narsa qilmaydi.
sys.path.insert(0, str(core.PROJECT_ROOT / "Evaluation" / "Online" / "03_tracing"))
import rag_spans  # noqa: E402
# 6-bosqich: 👍/👎 bahosi shu trace'ga yoziladi (Evaluation/Online/06_user_feedback).
sys.path.insert(0, str(core.PROJECT_ROOT / "Evaluation" / "Online" / "06_user_feedback"))
import user_feedback  # noqa: E402

PROVIDER_URLS = {  # document_type prefiksi -> asl data manbasi
    "statsbomb": "https://github.com/statsbomb/open-data",
    "wyscout": "https://figshare.com/collections/Soccer_match_event_dataset/4415000",
    "skillcorner": "https://github.com/SkillCorner/opendata",
}


def make_evidence(number: int, chunk, payload: dict) -> Evidence:
    """Chunk -> Evidence: matn + hujjatga havola (manba, fayl, sahifa, chunk raqami)."""
    location = documents.locate(payload.get("document_id") or "")
    doc_type = payload.get("document_type") or ""
    return Evidence(
        evidence_id=str(number), title=f"{chunk.source}" + (f" · page {chunk.page}" if chunk.page else ""),
        text=chunk.text, score=round(chunk.score, 4), source=chunk.source, page=chunk.page,
        document_id=payload.get("document_id"), chunk_index=payload.get("chunk_index"),
        source_name=location[0] if location else None, filename=location[1] if location else None,
        provider_url=PROVIDER_URLS.get(doc_type.split("_")[0]),
        metadata={k: payload.get(k) for k in ("file_type", "topic", "language", "document_type")},
    )


STEP_NAMES = {
    "01": "User Question", "02": "Query Embedding", "03": "Similarity Search", "04": "Top-k Retrieval",
    "05": "Prompt Construction", "06": "LLM Generation", "07": "Answer + Sources",
}


# LLM only rejimi: hujjat yo'q, kontekst qoidalari yo'q — model faqat o'z bilimi bilan javob beradi.
LLM_ONLY_SYSTEM_PROMPT = "You are a football analysis assistant. Answer the question. Answer in the same language as the question."


def llm_detail(asked: str, used: str) -> str:
    """06-bosqich izohi: zaxira LLM ishlagan bo'lsa — buni halol ko'rsatamiz."""
    model = get_model_name(used)
    return model if asked == used else f"{asked} ishlamadi -> zaxira: {used} ({model})"


def run_llm_only(request: InvestigateRequest) -> InvestigateResponse:
    """RAG'siz: savol to'g'ridan-to'g'ri LLM'ga. 02–05 bosqichlar ishlamaydi, manba bo'lmaydi."""
    model_name = get_model_name(request.llm)
    start = time.perf_counter()
    question = prepare_question(request.question)
    steps = [Step(id="01", name=STEP_NAMES["01"], status="done", duration_ms=round((time.perf_counter() - start) * 1000, 1))]
    for step_id in ("02", "03", "04", "05"):
        steps.append(Step(id=step_id, name=STEP_NAMES[step_id], status="skipped", detail="RAG o'chirilgan"))

    messages = [{"role": "system", "content": LLM_ONLY_SYSTEM_PROMPT}, {"role": "user", "content": question}]
    start = time.perf_counter()
    try:
        answer, used = generate_answer_with_fallback(messages, request.llm)
    except Exception as error:
        steps.append(Step(id="06", name=STEP_NAMES["06"], status="failed", detail=type(error).__name__))
        return InvestigateResponse(question=question, answer=None, answered=False, llm=request.llm, model=model_name,
                                   mode="llm_only", evidence=[], steps=steps, error=f"{type(error).__name__}: {error}")
    model_name = get_model_name(used)
    steps.append(Step(id="06", name=STEP_NAMES["06"], status="done",
                      duration_ms=round((time.perf_counter() - start) * 1000, 1), detail=llm_detail(request.llm, used)))
    steps.append(Step(id="07", name=STEP_NAMES["07"], status="done", detail="manba yo'q — modelning o'z bilimi"))
    return InvestigateResponse(question=question, answer=answer, answered=True, llm=used, model=model_name,
                               mode="llm_only", evidence=[], steps=steps)


def build_filter(request: InvestigateRequest):
    """UI'dagi tanlovlardan Qdrant filter yasaydi (hech narsa tanlanmagan bo'lsa — None)."""
    conditions = []
    for key, values in [("document_id", request.document_ids), ("file_type", request.file_types),
                        ("topic", request.topics), ("language", request.languages)]:
        if values:
            conditions.append(FieldCondition(key=key, match=MatchAny(any=values)))
    return Filter(must=conditions) if conditions else None


class QdrantUnavailable(Exception):
    """Qdrant ulanmagan: backend 503 qaytaradi, Phoenix'da trace qizil (ERROR) bo'lib qoladi."""


def run(request: InvestigateRequest) -> InvestigateResponse:
    """Bitta savol = bitta trace: barcha qadamlar (va LLM chaqiruvlari) shu root span ichida."""
    with rag_spans.investigation(request) as root:
        if request.mode == "rag":  # LLM only rejimiga Qdrant kerak emas
            qdrant = core.check_qdrant()
            if not qdrant["connected"]:  # span ichida: xato error rate'ga va Metrics grafigiga tushadi
                raise QdrantUnavailable(f"Qdrant ulanmagan: {qdrant['error']}")
        response = run_llm_only(request) if request.mode == "llm_only" else run_rag(request)
        rag_spans.finish(root, response)
        response.trace_id = user_feedback.current_trace_id(root)
        return response


def run_rag(request: InvestigateRequest) -> InvestigateResponse:
    steps: list[Step] = []

    def timed(step_id: str, func, detail=lambda result: ""):
        start = time.perf_counter()
        with rag_spans.step(step_id) as span:  # Phoenix: qadam span'i (vaqt + natija)
            result = func()
            rag_spans.describe(span, step_id, result, embedding_model=core.settings.embedding_model_name)
        steps.append(Step(id=step_id, name=STEP_NAMES[step_id], status="done",
                          duration_ms=round((time.perf_counter() - start) * 1000, 1), detail=detail(result)))
        return result

    collection = request.collection or core.settings.qdrant_collection
    model_name = get_model_name(request.llm)

    question = timed("01", lambda: prepare_question(request.question))
    model = core.get_embedding_model()
    vector = timed("02", lambda: embed_question(question, model), lambda v: f"{len(v)} ta son")
    with core.qdrant_lock:
        points = timed("03", lambda: similarity_search(core.get_qdrant_client(), collection, vector,
                                                       query_filter=build_filter(request)),
                       lambda p: f"{len(p)} ta chunk solishtirildi")
    chunks = timed("04", lambda: select_top_k(points, k=request.k), lambda c: f"{len(c)} ta mos chunk")

    evidence = [make_evidence(n, c, p.payload) for n, (c, p) in enumerate(zip(chunks, points), start=1)]

    if not chunks:  # mos dalil yo'q — LLM chaqirilmaydi, javob o'ylab topilmaydi
        for step_id in ("05", "06"):
            steps.append(Step(id=step_id, name=STEP_NAMES[step_id], status="skipped", detail="mos chunk yo'q"))
        steps.append(Step(id="07", name=STEP_NAMES["07"], status="done", detail="manba yo'q"))
        return InvestigateResponse(question=question, answer=NO_ANSWER, answered=False, llm=request.llm,
                                   model=model_name, evidence=[], steps=steps)

    messages = timed("05", lambda: build_messages(question, chunks), lambda m: f"{len(m)} ta xabar")
    try:
        answer, used = timed("06", lambda: generate_answer_with_fallback(messages, request.llm),
                             lambda result: llm_detail(request.llm, result[1]))
    except Exception as error:  # LLM sozlanmagan yoki ishlamayapti — halol xato
        steps.append(Step(id="06", name=STEP_NAMES["06"], status="failed", detail=type(error).__name__))
        return InvestigateResponse(question=question, answer=None, answered=False, llm=request.llm,
                                   model=model_name, evidence=evidence, steps=steps,
                                   error=f"{type(error).__name__}: {error}")

    steps.append(Step(id="07", name=STEP_NAMES["07"], status="done", detail=f"{len(evidence)} ta manba"))
    return InvestigateResponse(question=question, answer=answer, answered=True, llm=used,
                               model=get_model_name(used), evidence=evidence, steps=steps)
