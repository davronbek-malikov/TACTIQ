# 02 Integration: TACTIQ'ni Phoenix'ga ulash

**Maqsad:** TACTIQ'ga savol berilganda Phoenix UI'da **`tactiq`** project'i paydo bo'lishi va har bir savol trace bo'lib yozilishi.

**Shart:** [01_setup_phoenix](../01_setup_phoenix/README.md) checklist'i bajarilgan (Phoenix ishlayapti, kutubxonalar o'rnatilgan, `.env` da manzil bor).

## Qanday ishlaydi

TACTIQ'ning barcha LLM chaqiruvlari (Qwen/Ollama, Groq, Gemini) bitta joyda, [`llm_generation.py`](../../../Retrieval_Generation/06_llm_generation/llm_generation.py) da, **`openai` client** orqali bajariladi.
`register(auto_instrument=True)` bir marta chaqirilsa, `openai` kutubxonasining har bir chaqiruvi **avtomatik** yoziladi. **RAG kodi o'zgarmaydi.**

```
TACTIQ savol -> retrieve -> prompt -> openai client -> LLM
                                           |
                                           +-- (avtomatik) -> Phoenix :6006/v1/traces -> UI
```

## Fayllar

| Fayl | Vazifasi |
|---|---|
| [`phoenix_tracing.py`](phoenix_tracing.py) | `setup_tracing()`: `.env` dan manzilni o'qib, `register()` ni chaqiradi. Ulanish kodi **bitta joyda** |
| [`first_trace.py`](first_trace.py) | demo: TACTIQ'ga 1 ta savol beradi, UI'da birinchi trace paydo bo'ladi |
| [`UI/backend/main.py`](../../../UI/backend/main.py) | backend ishga tushganda `setup_tracing()` chaqiriladi, shuning uchun UI chat'dagi har bir savol Phoenix'ga boradi |

Ulanishning butun kodi:
```python
from phoenix.otel import register

register(
    project_name="tactiq",       # Phoenix UI'dagi papka nomi
    protocol="http/protobuf",    # HTTP orqali :6006 ga (gRPC :4317 emas)
    auto_instrument=True,        # openai chaqiruvlarini avtomatik yozadi
    batch=True,                  # fonda yuboradi: javob tezligiga ta'sir qilmaydi
)
```

## Ishga tushirish

**1) Demo: birinchi trace**
```bash
python Evaluation/Online/02_integration/first_trace.py
python Evaluation/Online/02_integration/first_trace.py "How do teams break a high press?"
```
Terminalda `[phoenix] tracing yoqildi: http://localhost:6006 (project: tactiq)` va javob chiqadi.

**2) Real ishlatish: TACTIQ UI orqali**
```bash
python UI/backend/main.py                 # backend (port: TACTIQ_API_PORT, default 8000)
cd UI/frontend && npm run dev             # frontend: http://localhost:3000
```
UI chat'da savol bering, keyin `http://localhost:6006` -> **tactiq** ni oching.
Backend tracing kodini **ishga tushish paytida** yoqadi, shuning uchun o'zgarishdan keyin backend'ni qayta ishga tushiring.

## Natija: UI'da nima ko'rinadi

| Ko'rinadi ✅ | Hali ko'rinmaydi ⏳ (3-bosqich: Tracing) |
|---|---|
| `tactiq` project'i, trace'lar soni | embedding va Qdrant qidiruvi alohida span sifatida |
| LLM'ga borgan **to'liq prompt** (chunk'lar ham ichida) | qaysi chunk qanday **score** bilan topilgani |
| LLM javobi | "savol -> retrieval -> generation" daraxti |
| model nomi, token soni, latency | |
| fallback ishlasa: ikkala urinish ham | |

Hozir har bir trace bitta **`ChatCompletion`** span'idan iborat. Talabalar avval **avtomatik** nima olinishini ko'rishadi, keyin 3-bosqichda **qo'lda** nima qo'shish kerakligini tushunishadi.

## Muammolar va yechimlar

| Belgi | Sabab | Yechim |
|---|---|---|
| `Failed to export traces to localhost:4317` | gRPC tanlangan, lekin Docker'da faqat 6006 ochilgan | `protocol="http/protobuf"` ([`phoenix_tracing.py`](phoenix_tracing.py) da bor) |
| `[phoenix] PHOENIX_COLLECTOR_ENDPOINT yo'q` | `.env` da manzil yo'q | 01-bosqich, 11-qadam |
| `[phoenix] arize-phoenix-otel o'rnatilmagan` | `.venv` faollashtirilmagan yoki kutubxona yo'q | `pip install -r requirements.txt` |
| Trace yo'q, xato ham yo'q | Phoenix o'chiq | `docker start phoenix` |
| Backend: `error while attempting to bind on address ... 8000` | 8000-portni boshqa dastur band qilgan | `TACTIQ_API_PORT=8001` va frontend'da `NEXT_PUBLIC_API_URL=http://localhost:8001` |

## Muhim qaror: tracing faqat app'da

Tracing **backend** va **demo**da yoqiladi, **offline evaluation** script'larida yoqilmaydi.
Offline eval avvalgidek o'zgarishsiz ishlaydi. Phoenix'dagi `tactiq` project'iga esa faqat TACTIQ UI orqali berilgan savollar boradi, golden dataset savollari aralashib ketmaydi.

## Keyingi qadam

[`03_tracing/`](../03_tracing/README.md): retrieval'ga qo'lda span qo'shish, ya'ni qaysi chunk'lar qanday score bilan topilganini UI'da ko'rish.
