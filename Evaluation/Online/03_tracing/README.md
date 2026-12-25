# 03 Tracing: Retrieval va Generation'ni Phoenix'da ko'rish

**Maqsad:** har bir savol Phoenix'da **to'liq daraxt** bo'lib ko'rinishi: qaysi chunk'lar qanday score bilan topildi, har bir qadam qancha vaqt oldi, LLM nima javob berdi.

**Shart:** [02_integration](../02_integration/README.md) bajarilgan (Phoenix'da `tactiq` project'i bor).

## Muammo: 2-bosqichdan keyin nima yetishmaydi

Auto-instrumentation faqat `openai` chaqiruvini ko'radi:
```
ChatCompletion (2.0 s)      <- faqat LLM
```
- qaysi chunk'lar topilgani va ularning **score**'i ko'rinmaydi
- retrieval qancha vaqt olgani ko'rinmaydi
- chunk topilmagan savollar **umuman ko'rinmaydi** (LLM chaqirilmaydi, demak trace ham yo'q)
- fallback ishlasa, bitta savol **2 ta alohida trace** bo'ladi

## Yechim: qo'lda span'lar

```
TACTIQ investigate                CHAIN      savol -> javob, rejim, tanlangan / javob bergan LLM
 ├── 01 User Question             CHAIN      tozalangan savol
 ├── 02 Query Embedding           EMBEDDING  model, vektor o'lchami (384)
 ├── 03 Similarity Search         RETRIEVER  Qdrant topgan 10 ta nomzod: matn, score, manba
 ├── 04 Top-k Retrieval           CHAIN      min_score (0.3) va k'dan o'tganlari: LLM'ga aynan shular boradi
 ├── 05 Prompt Construction       CHAIN      xabarlar soni
 └── 06 LLM Generation            CHAIN      javob, qaysi LLM javob berdi
      └── ChatCompletion          LLM        to'liq prompt, tokenlar (avtomatik, 2-bosqichdan)
```

| Span turi | Phoenix'da nima beradi |
|---|---|
| **CHAIN** | oddiy qadam: kirish, chiqish, vaqt |
| **EMBEDDING** | embedding modeli nomi |
| **RETRIEVER** | chunk'lar **jadval** bo'lib ko'rinadi: matn, score, metadata |
| **LLM** | prompt, javob, tokenlar (avtomatik) |

## Fayllar

| Fayl | Vazifasi |
|---|---|
| [`rag_spans.py`](rag_spans.py) | span yordamchilari: `investigation()` (root), `step()` (qadam), `describe()` (natijani yozish), `finish()` (javob) |
| [`UI/backend/investigate.py`](../../../UI/backend/investigate.py) | **TACTIQ'dagi o'zgarish:** `run()` root span bilan o'raldi, `timed()` ichida har bir qadam span bo'ldi |

RAG kodiga ([`Retrieval_Generation/`](../../../Retrieval_Generation/)) tegilmadi. Barcha qadamlar backend'da allaqachon `timed()` yordamchisi orqali o'tar edi (UI'dagi progress uchun), shuning uchun span'ni **bitta joyga** qo'shish yetarli bo'ldi:

```python
def timed(step_id, func, detail=...):
    start = time.perf_counter()
    with rag_spans.step(step_id) as span:      # <- qo'shildi: qadam span'i
        result = func()
        rag_spans.describe(span, step_id, result)  # <- qo'shildi: natija span'ga
    ...
```

**Asosiy g'oya:** OpenTelemetry span'lari **ichma-ich** ochiladi. `06 LLM Generation` span'i ochiq turganda `openai` chaqirilsa, avtomatik LLM span'i **shuning ichiga** tushadi. Shuning uchun qo'lda va avtomatik span'lar bitta daraxtga birlashadi.

## Ishga tushirish

Backend'ni qayta ishga tushiring (span kodi ishga tushish paytida yuklanadi):
```bash
python UI/backend/main.py
```
UI chat'da savol bering, keyin `http://localhost:6006` -> **tactiq** -> trace'ni oching.

## Phoenix UI'da qanday tekshiriladi (daraxt ko'rinishi)

**Projects** sahifasida faqat sonlar ko'rinadi (Traces, Latency). Daraxt trace'ning **ichida**.

### 1) Trace'ni ochish

```
http://localhost:6006
  -> Projects -> [tactiq] kartochkasini bosing
     -> yuqorida "Spans | Traces | Sessions" -> Traces
        -> eng yuqoridagi "TACTIQ investigate" qatorini bosing
```

### 2) Ochilgan oyna: 3 qism

```
+--------------------------+-------------------------------+---------------------------------------+
| chap: trace'lar ro'yxati | o'rta: DARAXT                 | o'ng: tanlangan span tafsiloti        |
|                          |                               |                                       |
| status | kind            | TACTIQ investigate     633ms  | Input     what is low_block?          |
|   -    | chain           |  |- 01 User Question     0ms  | Output    LLM javobi [1]              |
|   v    | llm             |  |- 02 Query Embedding  16ms  | Metadata  mode, llm_requested, k,     |
|   x    | chain (xato)    |  |- 03 Similarity Search 8ms  |           filters                     |
|                          |  |- 04 Top-k Retrieval   0ms  |                                       |
|                          |  |- 05 Prompt            0ms  | Yuqorida: Latency, Total Cost         |
|                          |  '- 06 LLM Generation  606ms  |                                       |
|                          |      '- ChatCompletion 602ms  |                                       |
|                          |         610 token, $0.01      |                                       |
+--------------------------+-------------------------------+---------------------------------------+
```

### 3) Har bir span'ni bosib tekshiring

| # | Bosing | O'ngda nima ko'rinishi kerak | Tekshiruv ✅ |
|---|---|---|---|
| 1 | `TACTIQ investigate` | Input (savol), Output (javob), Metadata (`mode`, `llm_requested`, `k`, filtrlar) | savol va javob to'g'ri |
| 2 | `02 Query Embedding` | Attributes: `embedding.model_name`, `embedding.dimension = 384` | model nomi bor |
| 3 | `03 Similarity Search` | **Documents**: 10 ta chunk, har birida matn, **score**, manba | chunk'lar savolga mosmi? score'lar qancha? |
| 4 | `04 Top-k Retrieval` | Output: LLM'ga ketgan chunk'lar ro'yxati, `tactiq.selected_chunks` | nechta chunk 0.3 dan o'tdi |
| 5 | `06 LLM Generation` | Output: javob, `tactiq.llm_used` | qaysi LLM javob berdi |
| 6 | `ChatCompletion` | to'liq **prompt** (system + chunk'lar + savol), javob, tokenlar, narx | LLM'ga aynan nima bordi |

### 4) Yuqoridagi raqamlar

| Raqam | Ma'nosi |
|---|---|
| **Latency** | butun savol qancha vaqt oldi (root span) |
| **Total Cost** | LLM tokenlari narxi (Phoenix model nomidan hisoblaydi) |
| **Status** | xato bo'lsa qizil `ERROR`, aks holda `Unset` / `OK` |

### 5) Bilib qo'yish kerak

- **Span'lar tartibi biroz aralash bo'lishi mumkin** (`02` `01` dan oldin, `05` `06` dan keyin). Juda tez qadamlar (0 ms) bir xil vaqt belgisini oladi va Phoenix ularni aniq tartiblay olmaydi. Ma'lumot to'g'ri, faqat ko'rinish tartibi o'zgaradi.
- **`Unset` status xato emas:** OpenTelemetry'da muvaffaqiyatli span'larga status qo'yish shart emas. Xato bo'lsa `ERROR` (qizil ✕) bo'ladi.
- **Eski trace'lar o'zgarmaydi:** 2-bosqichda yozilgan trace'lar `ChatCompletion` bo'lib qoladi (bitta span). Daraxt faqat 3-bosqichdan keyingi **yangi** savollarda chiqadi.
- **Daraxt yo'q, faqat `ChatCompletion`:** backend eski kod bilan ishlayapti, uni qayta ishga tushiring.

## UI'da nimani ko'rish kerak (talabalar uchun mashq)

1. **Yaxshi savol** (`What are the weaknesses of a low block?`): 7 ta span, `03` da 10 ta chunk, `04` da 2 tasi tanlangan, `06` ichida LLM span'i
2. **Ma'nosiz savol** (`xyzzy qwerty plugh`): `03` da chunk'lar bor, lekin score'lar past, `04` da 0 ta tanlangan, `05` va `06` yo'q. Root span'da `tactiq.answered = false`. **2-bosqichda bu savol umuman ko'rinmas edi**
3. **Fallback:** LLM xato bersa, `06` ichida 2 ta LLM span bo'ladi (biri qizil), lekin trace **bitta**
4. **Qaysi qadam sekin?** Har bir span'ning vaqtini solishtiring: odatda eng uzoq qadam `06` (LLM)

## Qayerga qarash kerak

| Savol | Qaysi span |
|---|---|
| Retrieval to'g'ri chunk topdimi? | `03 Similarity Search`: chunk matni va score |
| Nega javob yo'q? | `04 Top-k Retrieval`: `tactiq.selected_chunks = 0` (hamma score < 0.3) |
| LLM'ga aynan nima bordi? | `ChatCompletion`: to'liq prompt |
| Fallback ishladimi? | root: `tactiq.llm_used` va metadata ichidagi `llm_requested` farq qiladi |

## Keyingi qadam

[`04_operational_metrics/`](../04_operational_metrics/README.md): latency, token, narx va xatolarni **ko'p trace bo'yicha** kuzatish (Phoenix Dashboards).
