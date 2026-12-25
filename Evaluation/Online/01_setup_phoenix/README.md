# 01 Setup: Phoenix

Phoenix serveri va TACTIQ Python muhitini tayyorlash. **Kod yozilmaydi.**

> **Setup = server (Docker) + ulagich (pip) + manzil (.env)**
> Server trace'larni saqlaydi, ulagich ularni yuboradi, manzil esa qayerga yuborishni aytadi.

## Checklist

### Phase A: Docker & Phoenix Server (1–6)

| # | ☐ | Qadam | CHECK | FIX |
|---|---|---|---|---|
| 1 | ☐ | **Docker o'rnatilgan** | `docker --version` | Docker Desktop o'rnating (docker.com) |
| 2 | ☐ | **Docker ishlayapti** | `docker info` | Docker Desktop'ni oching, *Engine running* bo'lishini kuting |
| 3 | ☐ | **6006-port bo'sh** | Windows: `netstat -ano \| findstr :6006` · Mac: `lsof -i :6006` | Portni bo'shating (Windows: `taskkill /PID <PID> /F`, Mac: `kill <PID>`) yoki boshqa port bering: `-p 127.0.0.1:6007:6006` |
| 4 | ☐ | **Internet (faqat 1-marta)** | `docker pull arizephoenix/phoenix:latest` | Image ~1.5 GB, birinchi marta internet kerak |
| 5 | ☐ | **Phoenix konteyneri** | `docker ps` → `phoenix` **Up** | pastdagi [5-qadam buyrug'i](#5-qadam-phoenixni-ishga-tushirish) |
| 6 | ☐ | **Phoenix UI ochiladi** | brauzerda `http://localhost:6006` | `docker logs phoenix` · login so'rasa, `PHOENIX_ENABLE_AUTH=false` tushib qolgan |

### Phase B: Python & TACTIQ muhiti (7–11)

| # | ☐ | Qadam | CHECK | FIX |
|---|---|---|---|---|
| 7 | ☐ | **Python 3.10+** | Windows: `python --version` · Mac: `python3 --version` | Python 3.10+ o'rnating (python.org) |
| 8 | ☐ | **Virtual muhit (.venv)** | Windows: `.venv\Scripts\activate` · Mac: `source .venv/bin/activate` → qator boshida `(.venv)` | Windows: `python -m venv .venv` · Mac: `python3 -m venv .venv`, keyin faollashtiring |
| 9 | ☐ | **LLM kutubxonasi** | `pip show openai` | `pip install openai` |
| 10 | ☐ | **Phoenix kutubxonalari** | `pip show arize-phoenix-otel` | `pip install arize-phoenix-otel openinference-instrumentation-openai` |
| 11 | ☐ | **.env sozlamalari** | `.env` faylini oching | pastdagi [11-qadam](#11-qadam-env) qatorlarini qo'shing |

| Guruh | Qadamlar | Natija |
|---|---|---|
| **Server** | 1–6 | Phoenix ishlayapti, UI ochiladi |
| **Ulagich** | 7–10 | Python kodi Phoenix'ga trace yubora oladi |
| **Sozlama** | 11 | kod trace'larni qayerga yuborishni biladi |

✅ **Setup tugadi:** 11 ta katakcha belgilangan, `localhost:6006` login'siz ochiladi va **default** project ko'rinadi. Trace'lar hali yo'q, bu normal: ular 2-bosqichda paydo bo'ladi.

## 5-qadam: Phoenix'ni ishga tushirish

Buyruqni **bitta qatorda** ko'chiring.

**Mac Terminal** (o'zgarishsiz ishlaydi):
```bash
docker run -d --name phoenix --restart unless-stopped -p 127.0.0.1:6006:6006 -v phoenix_data:/mnt/data -e PHOENIX_WORKING_DIR=/mnt/data -e PHOENIX_ENABLE_AUTH=false arizephoenix/phoenix:latest
```

**Windows PowerShell / CMD:**
```powershell
docker run -d --name phoenix --restart unless-stopped -p 127.0.0.1:6006:6006 -v phoenix_data:/mnt/data -e PHOENIX_WORKING_DIR=/mnt/data -e PHOENIX_ENABLE_AUTH=false arizephoenix/phoenix:latest
```

**Windows Git Bash** (oldida `MSYS_NO_PATHCONV=1`, aks holda Git Bash `/mnt/data` yo'lini `C:/Program Files/Git/mnt/data` ga aylantirib yuboradi):
```bash
MSYS_NO_PATHCONV=1 docker run -d --name phoenix --restart unless-stopped -p 127.0.0.1:6006:6006 -v phoenix_data:/mnt/data -e PHOENIX_WORKING_DIR=/mnt/data -e PHOENIX_ENABLE_AUTH=false arizephoenix/phoenix:latest
```

| Qism | Ma'nosi |
|---|---|
| `-d` | fonda ishlaydi, terminal band bo'lmaydi |
| `--restart unless-stopped` | Docker (yoki kompyuter) qayta yoqilganda Phoenix ham **o'zi yoqiladi**. Faqat `docker stop phoenix` qilinsa to'xtab turadi |
| `--name phoenix` | konteyner nomi: keyin `docker stop phoenix` kabi boshqarish oson |
| `-p 127.0.0.1:6006:6006` | `manzil:kompyuter_porti:konteyner_porti`. `127.0.0.1` = Phoenix **faqat shu kompyuterdan** ochiladi (Wi-Fi'dagi boshqalar ko'rmaydi). Portni o'zgartirish uchun faqat o'rtadagi raqam o'zgaradi |
| `-v phoenix_data:/mnt/data` | trace'lar Docker volume'da **saqlanadi**, konteyner o'chirilsa ham yo'qolmaydi |
| `-e PHOENIX_WORKING_DIR=/mnt/data` | Phoenix bazasini (`phoenix.db`) volume ichiga yozadi |
| `-e PHOENIX_ENABLE_AUTH=false` | login o'chiriladi. Phoenix v23+ da login standart holatda **yoqilgan** |

Muvaffaqiyatli ishga tushganini loglardan bilish mumkin (`docker logs phoenix`):
```
💾 Storage   Database        sqlite:////mnt/data/phoenix.db
🔐 Auth      Authentication  ➖ Disabled
🚀 Phoenix is up and running — open http://localhost:6006 to get started.
```

### Boshqaruv buyruqlari

| Buyruq | Nima qiladi |
|---|---|
| `docker stop phoenix` | to'xtatish (trace'lar saqlanib qoladi) |
| `docker start phoenix` | qayta yoqish |
| `docker logs phoenix` | loglar va xatolar |
| `docker rm -f phoenix` | konteynerni o'chirish (volume'dagi trace'lar qoladi) |

### Phoenix manzillari

| Manzil | Vazifasi |
|---|---|
| `http://localhost:6006` | UI |
| `http://localhost:6006/v1/traces` | trace qabul qilish (OTLP over HTTP): TACTIQ shu manzilga yuboradi |
| `http://localhost:6006/mcp` | MCP server: Claude Code Phoenix'dan trace o'qiy oladi (bonus) |
| `localhost:4317` | trace qabul qilish (gRPC). Ochilmagan, bizga HTTP yetarli |

## 10-qadam: Phoenix kutubxonalari

Avval `.venv` faollashtiriladi, keyin o'rnatiladi. Qator boshida **`(.venv)`** ko'rinmasa, kutubxonalar tizimga o'rnatiladi va TACTIQ ularni ko'rmaydi.

**Windows (PowerShell):**
```powershell
.venv\Scripts\activate
pip install arize-phoenix-otel openinference-instrumentation-openai
pip show arize-phoenix-otel
```
PowerShell *"running scripts is disabled"* desa, bir marta: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**Mac (Terminal):**
```bash
source .venv/bin/activate
pip install arize-phoenix-otel openinference-instrumentation-openai
pip show arize-phoenix-otel
```
`.venv` faollashganda Mac'da ham `pip` ishlaydi. Faollashmagan bo'lsa, `pip: command not found` chiqadi.

## 11-qadam: .env

Loyiha ildizidagi `.env` ga qo'shing:
```
PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006
PHOENIX_PROJECT_NAME=tactiq
```
Port o'zgartirilgan bo'lsa (masalan `-p 127.0.0.1:6007:6006`), manzil ham `http://localhost:6007` bo'ladi.

## Windows va Mac farqlari

| # | Qadam | Windows | Mac |
|---|---|---|---|
| 3 | Port tekshirish | `netstat -ano \| findstr :6006` | `lsof -i :6006` (hech narsa chiqmasa, bo'sh) |
| 3 | Portni bo'shatish | `taskkill /PID <PID> /F` | `kill <PID>` |
| 5 | `docker run` | Git Bash'da oldiga `MSYS_NO_PATHCONV=1` | o'zgarishsiz ishlaydi |
| 7 | Python | `python` | `python3` (Mac'da `python` ko'pincha yo'q) |
| 8 | `.venv` yaratish | `python -m venv .venv` | `python3 -m venv .venv` |
| 8 | `.venv` faollashtirish | `.venv\Scripts\activate` | `source .venv/bin/activate` |
| 10 | Skript xatosi | PowerShell'da `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` | bunday muammo yo'q |
| – | Terminal | PowerShell (VS Code: `` Ctrl + ` ``) | Terminal yoki iTerm (VS Code: `` Ctrl + ` ``) |

Qolgan qadamlar (1, 2, 4, 6, 9, 11) ikkalasida bir xil.

**Mac uchun eslatmalar:**
- **Apple Silicon (M1/M2/M3/M4):** Docker Desktop'ning *Apple Silicon* versiyasini o'rnating. Phoenix image ARM uchun ham chiqariladi, alohida sozlash kerak emas.
- **`lsof` natijasi:** `COMMAND` ustunida `com.docker` ko'rinsa, port Docker'da, ya'ni ehtimol Phoenix allaqachon ishlab turibdi. `docker ps` bilan tekshiring va `kill` qilmang.
- **`kill` dan oldin** `COMMAND` ustuniga qarang: kerakli dasturni o'chirib qo'ymang.

## Bilish kerak

- **Port:** 6006 faqat Phoenix'ning standart porti. U faqat Phoenix **ishga tushayotganda** bo'sh bo'lishi kerak.
- **Docker qayta yoqilganda:** `--restart unless-stopped` tufayli Phoenix o'zi ishga tushadi. Bu qo'shimchasiz yaratilgan konteyner uchun bir marta: `docker update --restart unless-stopped phoenix`.
- **Phoenix doim yoqiq bo'lishi shart emas:** u faqat kuzatuvchi. O'chiq bo'lsa ham TACTIQ ishlayveradi, faqat o'sha vaqtdagi trace'lar yozilmaydi.
- **Xavfsizlik:** `127.0.0.1` tufayli Phoenix **faqat o'z kompyuteringizdan** ochiladi: o'qituvchida o'qituvchining, har bir talabada o'z kompyuterida. `127.0.0.1` siz (`-p 6006:6006`) port **butun tarmoqqa** ochiladi va login o'chiq bo'lgani uchun bir Wi-Fi'dagi istalgan odam `http://<sizning-IP>:6006` orqali trace'larni (savollar, javoblar, promptlar) ko'ra oladi. `PHOENIX_ENABLE_AUTH=false` faqat shu holatda, ya'ni lokal ishlash uchun to'g'ri. Serverga (production) chiqarilganda login yoqiladi va kod Phoenix'ga **API key** orqali ulanadi, chunki trace'larda foydalanuvchi savollari va javoblari bor.

## Keyingi qadam

[`02_integration/`](../02_integration/): TACTIQ kodiga `register()` qo'shib, birinchi trace'ni Phoenix UI'da ko'rish.
