# 06 User Feedback: 👍 / 👎

**Maqsad:** foydalanuvchining javobga bergan bahosini o'sha savolning trace'iga yozish.

**Shart:** [03_tracing](../03_tracing/README.md) bajarilgan (har bir savol Phoenix'da trace bo'ladi).

## Nima uchun kerak

[5-bosqichda](../05_online_evals/README.md) judge javob chunk'larga mosmi, shuni ko'radi. Foydalanuvchiga aslida nima kerak bo'lganini bilmaydi.

> **Savol:** *"Low block'ga qarshi qanday o'ynash kerak?"*
> **Javob:** *"Low block'ning zaif tomoni: raqib to'pni uzoq ushlab turadi."*
> Judge yuqori ball qo'yishi mumkin. Murabbiy esa 👎 bosadi: unga amaliy maslahat kerak edi.

## Qanday ishlaydi

```
1. Savol beriladi         backend javob bilan birga trace_id ni ham qaytaradi
2. 👍 yoki 👎 bosiladi     POST /api/feedback {trace_id, rating}
3. 👎 bo'lsa               sabab va izoh so'raladi (ixtiyoriy)
4. Phoenix                o'sha savolda `user_feedback` annotation'i (HUMAN)
```

| Tugma | score | label | explanation |
|---|---|---|---|
| 👍 | 1 | `up` | bo'sh |
| 👎 | 0 | `down` | sabab va izoh, masalan `incomplete: no example` |

Bitta trace = bitta baho. Foydalanuvchi fikrini o'zgartirsa, eski baho **yangilanadi**, nusxa ko'paymaydi.

## Fayllar

| Fayl | Vazifasi |
|---|---|
| [`user_feedback.py`](user_feedback.py) | `current_trace_id()`: savol trace'ining ID'si; `save_feedback()`: bahoni Phoenix'ga yozish |
| [`UI/backend/main.py`](../../../UI/backend/main.py) | `POST /api/feedback` |
| [`UI/backend/investigate.py`](../../../UI/backend/investigate.py) | javobga `trace_id` qo'shiladi |
| [`feedback-bar.tsx`](../../../UI/frontend/src/components/investigate/feedback-bar.tsx) | javob ostidagi tugmalar va sabab formasi |

## Sinab ko'rish

1. Backend'ni qayta ishga tushiring (yangi endpoint shunda yuklanadi)
2. http://localhost:3000/investigate da savol bering
3. Javob ostida 👎 ni bosing, *Incomplete* ni tanlab, **Send** ni bosing
4. Phoenix -> `tactiq` -> **Traces** -> o'sha savolni oching

| Qayerda | Nima ko'rinadi |
|---|---|
| Tepada, Latency yonida | `user_feedback μ 0.00` = 👎, `μ 1.00` = 👍 |
| `TACTIQ investigate` -> **Annotations** -> **Table** | baho, **sabab va izoh** |

Judge ham baholagan bo'lsa, uning ballari shu yerda yonma-yon turadi. Baho ikki joyga yoziladi (trace va span), chunki Phoenix trace bahosining sababini ko'rsatmaydi.

## 👎 olgan savollarni topish

`tactiq` -> **Spans** -> filter maydoni:

| Savol | Filtr |
|---|---|
| Barcha 👎 | `annotations['user_feedback'].score == 0` |
| Barcha 👍 | `annotations['user_feedback'].score == 1` |

## Judge va foydalanuvchini solishtirish

| Judge | Foydalanuvchi | Ehtimoliy ma'nosi |
|---|---|---|
| yuqori | 👍 | hammasi joyida |
| past | 👎 | aniq muammo: birinchi shuni tuzatish kerak |
| **yuqori** | **👎** | judge ko'rmagan muammo: javob amaliy emas, hujjat eskirgan yoki judge xato qilgan |
| **past** | **👍** | judge juda qattiq yoki foydalanuvchi xatoni sezmagan |

## Bilish kerak

- **Ko'pchilik tugmani bosmaydi.** Baho yo'qligi "yaxshi" degani emas.
- **👍 to'g'rilikni isbotlamaydi.** Ishonchli yozilgan xato javob ham 👍 olishi mumkin.
- **Darhol bosish:** trace'lar Phoenix'ga fonda, to'plab yuboriladi. Shuning uchun `save_feedback()` avval ularni yuboradi (`force_flush`), trace topilmasa qisqa kutib qayta urinadi.
- **Phoenix o'chiq bo'lsa:** javob baribir chiqadi. Tracing sozlanmagan bo'lsa, tugmalar ko'rinmaydi. Baho saqlanmasa, UI buni ochiq aytadi.
- **Maxfiylik:** baho va izoh faqat lokal Phoenix'ga yoziladi, LLM'ga yuborilmaydi.

## Keyingi qadam

`07_monitoring_alerts/`: metrikalarni vaqt bo'yicha kuzatish va chegara buzilsa ogohlantirish.
