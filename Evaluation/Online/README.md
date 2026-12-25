# Online Evaluation / Monitoring

RAG **deploy'dan keyin**, real foydalanuvchi savollari ustida kuzatiladi. Asbob: **Arize Phoenix** (open-source, OpenTelemetry).
Offline'dan asosiy farqi: online'da **to'g'ri javob (ground truth) yo'q**, shuning uchun faqat reference-free metrikalar ishlatiladi.

```
[1 Setup] -> [2 Integration] -> [3 Tracing] -> [4 Operatsion metrikalar] -> [5 Online Evals] -> [6 User feedback] -> [7 Monitoring + Alert]
                                                                                                                         |
     Offline (golden dataset -> eval -> deploy_or_stop)  <------------  [8 Feedback loop: yomon trace'lar]  <--------------+
```

## Asosiy tushunchalar

| Tushuncha | Ma'nosi |
|---|---|
| **Trace** | bitta savolning to'liq tarixi: savoldan javobgacha |
| **Span** | trace ichidagi bitta qadam: embedding, Qdrant qidiruv, LLM chaqiruvi |
| **Project** | trace'lar papkasi, masalan `tactiq` |
| **Evals** | trace'larga baho: LLM-as-judge yoki inson (👍/👎) |
| **OpenTelemetry** | trace'larni yuborish standarti, bitta kompaniyaga bog'liq emas |

## Ketma-ketlik

| # | Papka | Nima | Holati |
|---|---|---|---|
| 1 | [`01_setup_phoenix/`](01_setup_phoenix/README.md) | Phoenix serveri (Docker) + Python kutubxonalari + `.env` | ✅ |
| 2 | [`02_integration/`](02_integration/README.md) | TACTIQ'ni Phoenix'ga ulash: `register()`, LLM chaqiruvlari avtomatik yoziladi | ✅ |
| 3 | [`03_tracing/`](03_tracing/README.md) | Retrieval span qo'shish: qaysi chunk'lar topildi, score'lar, provider | ✅ |
| 4 | [`04_operational_metrics/`](04_operational_metrics/README.md) | latency, token, narx, xatolar (LLM judge kerak emas) | ✅ |
| 5 | [`05_online_evals/`](05_online_evals/README.md) | LLM-as-judge (sampling): retrieval relevance, faithfulness, answer relevance | ✅ |
| 6 | [`06_user_feedback/`](06_user_feedback/README.md) | UI'da 👍/👎, Phoenix'ga annotation bo'lib boradi | ✅ |
| 7 | [`07_monitoring_alerts/`](07_monitoring_alerts/README.md) | muntazam tekshirish, chegara buzilsa Telegram'ga xabar | ✅ |
| 8 | `08_feedback_loop/` | yomon trace'lar -> dataset -> golden dataset -> offline eval qayta | ⏳ |

- **1–3** ma'lumotni **yig'ish**, **4–6** uni **baholash**, **7–8** esa **harakat qilish**.
- Offline va online alohida modul emas, **bitta sikl**: online topgan muammo offline'da tuzatiladi va tekshiriladi.
