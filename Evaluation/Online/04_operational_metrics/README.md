# 04 Operational Metrics: tizim sog'lig'i

**Maqsad:** ko'p savol bo'yicha **tezlik, xarajat va barqarorlik**ni ko'rish. Asosiy usul **kodsiz**: Phoenix'ning **Metrics** tabi.

**Shart:** [03_tracing](../03_tracing/README.md) bajarilgan (har bir savol `TACTIQ investigate` trace'i bo'lib yoziladi).

> Operational metrics **tizim ishlayaptimi, tezmi va qanchaga tushyapti** degan savollarga javob beradi.
> Javob **sifatini** (to'g'rimi, to'qilmaganmi) o'lchamaydi: bu 5–6-bosqichlarning vazifasi.

| Online Monitoring | Savol | Bosqich |
|---|---|---|
| **A. Quality** (sifat) | javob to'g'rimi? | 5 (LLM-as-judge), 6 (👍/👎) |
| **B. Performance** (tezlik) | tez ishlayaptimi? | **4** ✅ |
| **C. Cost** (xarajat) | qanchaga tushyapti? | **4** ✅ |
| **D. Reliability** (barqarorlik) | buzilmayaptimi? | **4** ✅ |

**Yangi ma'lumot yig'ilmaydi:** 2–3-bosqichlarda trace'larga yozilgan narsalar faqat **jamlanib** ko'rsatiladi.

## Qayerda ko'rinadi

```
http://localhost:6006 -> Projects -> tactiq -> Metrics
```

**Avval vaqt oralig'ini to'g'rilang:** o'ng yuqoridagi **"7d Last 7 Days"** -> **Last 1 hour** yoki **Last 24 hours**.
"Last 7 Days" da har bir ustun = 1 kun, shuning uchun bugungi hamma savollar **bitta ustunga** yig'ilib qoladi va P95 kabi chiziqlar ko'rinmaydi.

## Metrics tabidagi barcha metrikalar

### B. Performance (tezlik)

| Grafik | Metrika | Ma'nosi |
|---|---|---|
| **Trace latency** | **P50** | savollarning **50%** i shundan tez javob oladi (odatiy foydalanuvchi) |
| | **P75** | **75%** i shundan tez |
| | **P90** | **90%** i shundan tez |
| | **P95** | **95%** i shundan tez: production'da asosiy kuzatiladigan ko'rsatkich |
| | **P99** | **99%** i shundan tez: eng sekin 1% |
| | **P99.9** | **99.9%** i shundan tez: juda kam uchraydigan eng yomon holatlar |
| | **Max** | eng sekin bitta savol |

**Nega average emas, P95?** 10 ta savol: `0.2 0.3 0.3 0.4 0.5 0.5 0.6 0.8 1.2 9.0` s. Average = **1.4 s**, lekin 9 ta foydalanuvchi 1.2 s dan tez javob olgan, bittasi esa 9 s kutgan. P50 = **0.5 s** odatiy tajribani, P95 = **9 s** esa o'sha norozi foydalanuvchini ko'rsatadi.

### C. Cost (xarajat)

| Grafik | Metrika | Ma'nosi |
|---|---|---|
| **Cost** | **prompt** | LLM'ga **yuborilgan** matn narxi (system + chunk'lar + savol) |
| | **completion** | LLM **yozgan** javob narxi |
| **Top models by cost** | **Input / Output / Reasoning** | qaysi model qancha sarflagani (Groq, Gemini) |
| **Token usage** | **prompt / completion** | tokenlar soni vaqt bo'yicha (TACTIQ: ~950 / ~170 savolga) |
| **Top models by tokens** | **Input / Output / Reasoning** | qaysi model qancha token ishlatgani |
| **Prompt token details** | **Input / Cache / Audio** | kirish tokenlari tafsiloti (cache = keshdan, arzonroq) |
| **Completion token details** | **Output** | foydalanuvchiga ko'rinadigan javob |
| | **Reasoning** | model ichki "fikrlashi": ko'rinmaydi, lekin **pul to'lanadi** (Groq'da bor) |

TACTIQ'da narxning **hammasi LLM'dan** keladi: embedding (`all-MiniLM-L6-v2`) va Qdrant lokal, ya'ni bepul. Lokal Qwen (Ollama) tanlansa, LLM ham **$0**.

### D. Reliability (barqarorlik) va yuklama

| Grafik | Metrika | Ma'nosi |
|---|---|---|
| **Traces** | **ok** | muvaffaqiyatli tugagan savollar |
| | **error** | xato bilan tugagan savollar (Qdrant o'chiq, LLM xatosi, API kaliti yo'q) |
| | ustun balandligi | **yuklama**: shu vaqtda nechta savol kelgani |
| **LLM spans** | **ok / error / unset** | LLM chaqiruvlari (unset = status belgilanmagan, xato emas) |
| **LLM span errors** | **error** | faqat LLM xatolari: limit, kalit, server |

**Qanday o'qiladi:** **Traces**'da error ko'paysa, tizimning biror joyi buzilgan. **LLM span errors** ham ko'paysa, aybdor LLM provider. Agar faqat **Traces**'da ko'paysa, muammo LLM'dan oldin (masalan Qdrant). Sababini bilish uchun qizil trace'ni oching.

### Hozircha bo'sh grafiklar

| Grafik | Kategoriya | Qachon to'ladi |
|---|---|---|
| **Tool spans / Tool span errors** | Reliability | TACTIQ "tool" ishlatmaydi, bo'sh qoladi |
| **Span annotation scores** | A. Quality | 5-bosqich: bitta qadam bahosi (masalan retrieval relevance) |
| **Trace annotation scores** | A. Quality | 5-bosqich: butun javob bahosi (masalan faithfulness) |
| **Session annotation scores** | A. Quality | 6-bosqich: suhbat bahosi (👍/👎) |

## Metrics tabida yo'q narsalar: filtrlar bilan (kodsiz)

`tactiq` -> **Traces** (yoki Spans) -> filter maydoni:

| Savol | Filtr |
|---|---|
| Faqat savollar (root span'lar) | `name == 'TACTIQ investigate'` |
| Xato bilan tugaganlar | `status_code == 'ERROR'` |
| Sekin savollar (1 s dan ko'p) | `latency_ms > 1000` |
| "Javob topilmadi" degan savollar (**no-answer**) | `attributes['tactiq']['answered'] == False` |
| Faqat LLM chaqiruvlari | `span_kind == 'LLM'` |

- Atribut nomidagi nuqta ichma-ichlikni bildiradi: `tactiq.answered` filtrda **`attributes['tactiq']['answered']`** deb yoziladi. `attributes['tactiq.answered']` hech narsa topmaydi.
- **Latency** ustunini bosib saralang: eng sekin savollar yuqoriga chiqadi. Birini oching: daraxtda qaysi qadam sekin ekani ko'rinadi (odatda `06 LLM`).
- **Foiz** filtrda chiqmaydi, faqat soni chiqadi: masalan *"12 tadan 4 tasi javobsiz = 33%"*.

## Kodsiz ko'rsatish rejasi (darsda)

| # | Blok | Qayerda | Nimani aytish kerak |
|---|---|---|---|
| 1 | B. Performance | Metrics -> **Trace latency** | P50 va P95 farqi: average nega aldaydi |
| 2 | B. Performance | Traces -> latency bo'yicha saralash -> eng sekin trace | qaysi qadam sekin (`06 LLM`) |
| 3 | C. Cost | Metrics -> **Cost**, **Top models by cost**, **Token usage** | narx LLM'dan keladi, reasoning tokenlari ham pullik |
| 4 | D. Reliability | Metrics -> **Traces** (ok/error), **LLM span errors** | xato qayerda: LLM'dami yoki undan oldin |
| 5 | D. Reliability | filtr: `status_code == 'ERROR'` -> qizil trace | xato sababi trace ichida yozilgan |
| 6 | Retrieval | filtr: `attributes['tactiq']['answered'] == False` | "javob yo'q" savollar: dalil yetishmaydi |

### Jonli tajriba: tizimni ataylab buzish

1. TACTIQ UI'da 3–4 ta oddiy savol bering
2. Qdrant'ni to'xtating: `docker stop tactiq-qdrant`
3. Yana savol bering: UI'da *"Qdrant ulanmagan"* xatosi chiqadi
4. Qdrant'ni qaytaring: `docker start tactiq-qdrant`
5. Metrics -> **Traces** grafigida **qizil (error)** ustun paydo bo'ladi. **LLM span errors** esa bo'sh qoladi, demak muammo LLM'da emas. Qizil trace'ni oching: `QdrantUnavailable: Qdrant ulanmagan: ...`

> *Metrikalarsiz muammoni foydalanuvchi shikoyat qilgandagina bilamiz. Metrikalar bilan o'zimiz birinchi bilamiz.*

## Ixtiyoriy: hisobot skripti (aniq foizlar bitta jadvalda)

Metrics tabi foizlarni bermaydi: error rate, fallback rate, no-answer rate. [`metrics_report.py`](metrics_report.py) ularni Phoenix API'dan o'qib, bitta jadvalga jamlaydi. LLM chaqirilmaydi, hech qanday to'lov yo'q.

```bash
python Evaluation/Online/04_operational_metrics/metrics_report.py            # oxirgi 24 soat
python Evaluation/Online/04_operational_metrics/metrics_report.py --hours 1  # oxirgi 1 soat
```

```
TEZLIK (Performance)
  Latency  avg 685.9 ms | P50 33.2 ms | P95 1729.0 ms | P99 4049.3 ms
    06 LLM Generation           384.7 ms
BARQARORLIK (Reliability)
  Error rate     8.3%  (1 ta)  {'ValueError': 1}
  Fallback rate  8.3%
NARX (Cost)
  Tokenlar       prompt 2418 | javob 641 | ~255 / savol
  Narx           jami $0.0013 | $0.00010 / savol (1000 savol = $0.10)
RETRIEVAL
  No-answer rate      33.3%  (mos chunk topilmadi)
  Top score (avg)     0.431  (chegara: 0.3)
```
Natija `results/metrics_<sana>.json` ga ham saqlanadi (git'ga tushmaydi).

| Kodsiz (Phoenix) | Skript |
|---|---|
| **"Qaysi savol?"**: alohida trace'lar, grafiklar | **"Necha foiz?"**: error rate, fallback rate, no-answer rate |

## Phoenix'da umuman yo'q: Service Availability

Phoenix faqat **kelgan** savollarni ko'radi. Backend butunlay o'chiq bo'lsa, savol kelmaydi va trace ham bo'lmaydi, ya'ni Phoenix buni sezmaydi.
Buning uchun tashqaridan `/api/health` ni har daqiqada tekshiradigan **uptime monitoring** kerak (7-bosqich).

## TACTIQ'dagi o'zgarish

Qdrant tekshiruvi root span'ning **ichiga** ko'chirildi ([`investigate.py`](../../../UI/backend/investigate.py), [`main.py`](../../../UI/backend/main.py)). Oldin Qdrant o'chiq bo'lsa, `503` xatosi tracing boshlanishidan **oldin** qaytar edi va bu xato Phoenix'ga tushmas edi. Endi u `QdrantUnavailable` bo'lib qizil trace'da ko'rinadi va **Traces** grafigining error ustuniga qo'shiladi. UI uchun javob o'zgarmadi (`503 Qdrant ulanmagan`).

## Bilish kerak

- **Eski trace'lar:** 2-bosqichdagi `ChatCompletion` trace'lari va backend testlari (tracing o'chirilishidan oldin) yuborgan trace'lar grafiklarga kiradi. Toza demo uchun ularni Phoenix'da o'chiring: `tactiq` -> trace'larni belgilang ☑ -> **Delete**.
- **Narx taxminiy:** Phoenix uni model nomi va tokenlardan o'zining narxlar jadvali bo'yicha hisoblaydi.
- **Vaqt:** Phoenix UI mahalliy vaqtni ko'rsatadi, skript esa UTC'da (Toshkent = UTC+5).

## Keyingi qadam

`05_online_evals/`: javob **sifatini** baholash (LLM-as-judge): retrieval relevance, faithfulness, answer relevance. Natijalar Metrics tabidagi **annotation scores** grafiklarida ko'rinadi.
