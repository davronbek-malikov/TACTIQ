# 05 Deploy yoki to'xtatish (CI/CD va Regression testing)

**Yangi versiyani foydalanuvchiga chiqaramizmi?** Qarorni inson emas, skript qiladi: ikkita tekshiruvdan o'tsa, deploy.

```
quality_gate.py (chegaralar) ─┐
                              ├─> deploy_or_stop.py ─> DEPLOY ✅ (exit 0) yoki STOP ⛔ (exit 1)
last_release.json (oldingi)  ─┘
```

## 2 ta tekshiruv

| Tekshiruv | Savol | Misol |
|---|---|---|
| **Quality gate** (4-blok) | metrika minimal chegaradan yuqorimi? | Correctness 0.70 < 0.75 -> STOP |
| **Regression test** | metrika oldingi release'dan ko'p tushmadimi? (> 0.05) | Correctness 0.95 -> 0.84: chegaradan baland, lekin -0.11 -> STOP |

Nima uchun ikkalasi kerak: chegara "eng yomoni shu" deydi. Regression test esa "avvalgidan yomonlashmasin" deydi.
Masalan, prompt'ni o'zgartirdingiz va Correctness 0.95 dan 0.80 ga tushdi. Chegaradan o'tdi, lekin RAG yomonlashdi.

## Fayllar

| # | Fayl | Nima qiladi |
|---|---|---|
| 1 | `deploy_or_stop.py` | quality gate + regression test, keyin deploy yoki stop |
| 2 | `results/last_release.json` | oxirgi muvaffaqiyatli release metrikalari: keyingi regression test shu bilan solishtiradi |
| 3 | `.github/workflows/offline_eval.yml` (loyiha ildizida) | GitHub Actions: kod o'zgarganda `deploy_or_stop.py` ni avtomatik ishga tushiradi |

## CI/CD qanday ishlaydi

**CI (Continuous Integration):** har push yoki pull request'da GitHub serveri tekshiruvni o'zi ishga tushiradi.
**CD (Continuous Deployment):** tekshiruv PASS bo'lsa, deploy ham avtomatik bo'ladi.

```
git push -> GitHub Actions -> evaluation-gate job -> PASS -> deploy job
                                                  -> FAIL -> deploy job boshlanmaydi, commit qizil ❌
```

To'liq baholash (RAG + RAGAS) API kalit, Qdrant va ~20 daqiqa talab qiladi. Shuning uchun u lokal ishga tushiriladi,
`results/*_summary.json` commit qilinadi, CI esa shu natijalarni tekshiradi. Katta jamoalarda to'liq baholash
kuniga bir marta (nightly) yoki release oldidan alohida serverda ishlaydi.

## Darsda ko'rsatish

1. `python Evaluation/Offline/05_deploy_or_stop/deploy_or_stop.py`: birinchi marta "Oldingi release yo'q", DEPLOY ✅
2. Yana ishga tushiring: regression jadvali chiqadi (farq 0.000), DEPLOY ✅
3. `results/last_release.json` da `answer_correctness` ni 0.95 qiling va qayta ishga tushiring: regression, STOP ⛔
4. `thresholds.yaml` da bitta chegarani ko'taring: quality gate FAIL, STOP ⛔ (o'zgarishlarni qaytarishni unutmang)
