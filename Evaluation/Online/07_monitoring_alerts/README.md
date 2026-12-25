# 07 Monitoring + Alert: muammo haqida Telegram xabari

**Maqsad:** metrikalarni muntazam tekshirish va chegara buzilsa, telefonga xabar yuborish.

**Shart:** [04](../04_operational_metrics/README.md), [05](../05_online_evals/README.md) va [06](../06_user_feedback/README.md) bajarilgan.

## Nima uchun kerak

4–6-bosqichlar **o'lchaydi**, lekin natijani ko'rish uchun Phoenix'ni ochish kerak. 7-bosqich **o'zi xabar beradi**.

> Kechasi Docker muzlab qoldi, Qdrant javob bermayapti. Alert bo'lmasa, buni ertalab foydalanuvchi aytadi.
> Alert bo'lsa, bir necha daqiqada telefoningizga xabar keladi.

## Qanday ishlaydi

```
Har 5 daqiqada: o'lchash -> alerts.yaml bilan solishtirish -> holat o'zgardimi?
                                                               |-- yo'q -> jim turadi
                                                               |-- ha   -> Telegram: 🔴 buzildi / 🟢 tuzaldi
```

| Fayl | Vazifasi |
|---|---|
| [`alerts.yaml`](alerts.yaml) | chegaralar: kodga tegmasdan o'zgartiriladi |
| [`monitor.py`](monitor.py) | o'lchash, solishtirish, xabar yuborish |
| `results/state.json` | oxirgi holat: bir muammoga bitta xabar borishi uchun (git'ga tushmaydi) |

## Nimalar kuzatiladi

| Nom | Chegara | Qayerdan |
|---|---|---|
| `backend`, `qdrant`, `phoenix` | ketma-ket 2 marta javob yo'q | to'g'ridan-to'g'ri so'rov |
| `latency_p95_s` | > 10 s | 4-bosqich |
| `error_rate_pct` | > 5% | 4-bosqich |
| `cost_usd` | > $1 (24 soatda) | 4-bosqich |
| `faithfulness` | < 0.8 | 5-bosqich |
| `dislike_pct` | > 20% | 6-bosqich |

## Telegram'ni sozlash (bir marta)

1. Telegram'da **@BotFather** ga `/newbot` yozing, nom bering. U **token** beradi.
2. Token'ni loyiha ildizidagi `.env` ga yozing: `TELEGRAM_BOT_TOKEN=...`
3. Chat ID'ni toping: `python Evaluation/Online/07_monitoring_alerts/monitor.py --chat-id`
4. Skript botingiz havolasini ko'rsatadi. Uni oching va `/start` yozing: **@BotFather'ga emas, o'z botingizga** (bot sizga birinchi bo'lib yoza olmaydi).
5. Chiqqan `TELEGRAM_CHAT_ID=...` qatorini ham `.env` ga yozing.
6. Sinang: `python Evaluation/Online/07_monitoring_alerts/monitor.py --test`

**Token parol bilan teng:** uni hech kimga yubormang va git'ga qo'shmang. Tarqalib ketsa, @BotFather'da `/revoke` qiling.

## Ishga tushirish

```bash
python Evaluation/Online/07_monitoring_alerts/monitor.py            # bir marta
python Evaluation/Online/07_monitoring_alerts/monitor.py --watch    # to'xtovsiz, to'xtatish: Ctrl+C
```

```
  🟢 qdrant          ishlayapti
  🟢 latency_p95_s   6.6 (chegara: ko'pi bilan 10, 23 ta asosida)
  🔴 error_rate_pct  8.7 (chegara: ko'pi bilan 5, 23 ta asosida)
  ⚪ dislike_pct     ma'lumot kam: 3 / 10
```

🟢 joyida, 🔴 chegara buzilgan, ⚪ hali xulosa qilib bo'lmaydi.

## Yaxshi alert qoidalari

| Qoida | Bizda qanday |
|---|---|
| Kam ma'lumotda foizga ishonmaslik | `min_count`: 2 ta savoldan 1 xato = 50%, lekin alert emas |
| Bir martalik uzilishga xabar yubormaslik | `service_failures: 2` |
| Bir muammoga bitta xabar (alert fatigue) | faqat holat o'zgarganda |
| Tuzalganini ham aytish | 🟢 xabari |
| Nima qilish kerakligini aytish | har bir qoidada `action` |
| Xabar yo'qolmasligi | yuborilmasa, keyingi tekshiruvda qayta yuboriladi |

## Jonli tajriba

1. `alerts.yaml` da vaqtincha `check_every_minutes: 1` qiling va `--watch` ni yoqing
2. Qdrant'ni to'xtating: `docker stop tactiq-qdrant`
3. 2-tekshiruvda 🔴 xabar keladi
4. Qaytaring: `docker start tactiq-qdrant`. Keyingi tekshiruvda 🟢 xabar keladi

## Bilish kerak

- **Kompyuter o'chsa, kuzatuvchi ham to'xtaydi.** Production'da u alohida serverda ishlaydi.
- **faithfulness o'zi yangilanmaydi:** avval `online_evals.py` ishlashi kerak, u yangi savollarni baholaydi.
- **Maxfiylik:** Telegram'ga faqat metrika nomi, qiymati va maslahat boradi, foydalanuvchi savollari yuborilmaydi. `TACTIQ_OFFLINE=1` bo'lsa, hech narsa yuborilmaydi.
- **24 soatlik oyna:** eski xatolar oynadan chiqmaguncha yoki yangi savollar ko'paymaguncha 🔴 saqlanadi.
- **Industry'da** bu ishni ko'pincha Grafana, Prometheus yoki Datadog bajaradi, xabar Slack yoki PagerDuty'ga boradi. G'oyasi bir xil.

## Keyingi qadam

`08_feedback_loop/`: 👎 va past ball olgan savollarni golden dataset'ga qo'shish.
