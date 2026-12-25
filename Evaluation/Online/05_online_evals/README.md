# 05 Online Evals: javob sifati

**Maqsad:** real savollarga berilgan javoblarning **sifatini** avtomatik baholash. Bahoni boshqa LLM (**judge**) qo'yadi.

**Shart:** [03_tracing](../03_tracing/README.md) bajarilgan va `.env` da `GEMINI_API_KEY` bor.

## Nima uchun kerak

4-bosqich tezlik, narx va xatolarni o'lchadi. **A. Quality** ochiq qolgan edi, uni shu bosqich to'ldiradi.

> Chunk'da: *"Final 2:1 tugadi"*. RAG javobi: *"Final 3:1 tugadi"*.
> 4-bosqich uchun hammasi joyida: tez, arzon, xatosiz. Aslida javob **noto'g'ri**.

## Qanday ishlaydi

```
Phoenix trace'lari -> sampling -> judge LLM -> ballni kod hisoblaydi -> Phoenix'ga annotation
```

Skript javob berilgandan **keyin**, alohida ishlaydi: foydalanuvchi kutib qolmaydi.

## 3 ta metrika (0 dan 1 gacha)

| Metrika | Nimani solishtiradi | Hisoblash | Past bo'lsa |
|---|---|---|---|
| **retrieval_relevance** | savol ↔ chunk'lar | foydali chunk'lar / barcha chunk'lar | qidiruv ortiqcha chunk olib kelgan: embedding, chunking, top-k |
| **faithfulness** | chunk'lar ↔ javob | tasdiqlangan da'volar / barcha da'volar | LLM to'qigan (hallucination) |
| **answer_relevance** | savol ↔ javob | 1 = to'liq, 0.5 = qisman, 0 = yo'q | javob savoldan chetga chiqqan yoki "bilmayman" |

**Birga o'qiladi:** *"3:1 tugadi"* degan xato javobda answer_relevance = **1** (savolga mos), faithfulness = **0** (to'qilgan). Bitta metrika yetarli emas.

Judge faqat ha/yo'q hukm beradi (masalan "bu da'vo chunk'da bormi?"). Foizni **kod** hisoblaydi, shuning uchun ball qayerdan kelgani ko'rinadi.

## Ishga tushirish

```bash
python Evaluation/Online/05_online_evals/online_evals.py                # oxirgi 24 soat, hamma savol
python Evaluation/Online/05_online_evals/online_evals.py --hours 1      # oxirgi 1 soat
python Evaluation/Online/05_online_evals/online_evals.py --sample 0.2   # savollarning ~20% i (production)
python Evaluation/Online/05_online_evals/online_evals.py --force        # baholanganlarni ham qayta baholash
```

Oldin baholangan savollar o'tkazib yuboriladi: qayta ishga tushirilsa, faqat yangilari baholanadi.

## Phoenix'da ko'rish

| Qayerda | Nima ko'rinadi |
|---|---|
| Metrics -> **Trace annotation scores** | faithfulness va answer_relevance |
| Metrics -> **Span annotation scores** | uchala metrika |
| Trace'ni ochish -> `TACTIQ investigate` -> **Annotations** -> **Table** | ball va **izoh**: qaysi da'vo chunk'larda yo'q |
| **Spans** -> filtr: `annotations['faithfulness'].score < 0.7` | to'qilgan javoblar ro'yxati |

`retrieval_relevance` `03 Similarity Search` span'iga yoziladi, chunki u faqat qidiruvni baholaydi. Qolgan ikkitasi ikki joyga yoziladi: `TACTIQ investigate` span'iga (izohi **Annotations** panelida ko'rinadi) va butun trace'ga (tepadagi `μ` ball). Phoenix trace bahosining izohini ko'rsatmaydi, shuning uchun span ham kerak.

## Nimalar baholanmaydi

| Holat | Sababi |
|---|---|
| "Hujjatlarda javob topilmadi" | javob yo'q. Bu 4-bosqichdagi **no-answer rate** |
| Xato bilan tugagan savol | javob yo'q. Bu **error rate** |
| LLM only rejimi | chunk yo'q, solishtiradigan narsa yo'q |
| Lokal Qwen (Ollama) javoblari | **maxfiylik**: ular kompyuterda qolishi kerak, judge esa cloud'da |

## Bilish kerak

- **Judge ham xato qiladi.** Ball mutlaq haqiqat emas, signal. Past ball olgan trace'ni ochib, o'zingiz o'qing.
- **Promptni tekshirish shart.** Birinchi variantda `"Answer [1]."` degan bo'sh javob 1.00 olgan edi: judge da'volarni javobdan emas, chunk'lardan olgan. Prompt aniqlashtirilgach, 0 oldi. Promptni o'zgartirsangiz, ataylab buzilgan javoblar bilan qayta sinang.
- **Faithfulness faktni tekshirmaydi.** Chunk'ning o'zi xato bo'lsa, unga mos xato javob ham 1 oladi.
- **Offline ballari bilan to'g'ridan-to'g'ri solishtirmang.** Judge modeli bir xil, lekin u yerda RAGAS promptlari ishlaydi.
- **Maxfiylik:** savol, chunk'lar va javob Gemini'ga yuboriladi. `TACTIQ_OFFLINE=1` bo'lsa, skript to'xtaydi.
- **Narx:** har bir savolga 1 ta judge chaqiruvi. Bepul limitga (429) urilsa, kutib qayta urinadi. Baribir o'tmasa, savol "BAHOLANMADI" bo'lib qoladi va keyingi safar qayta baholanadi.

## Keyingi qadam

`06_user_feedback/`: UI'da 👍/👎. Judge bahosi yoniga haqiqiy inson fikri qo'shiladi.
