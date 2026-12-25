"""
MONITORING + ALERT: chegara buzilsa, Telegram'ga xabar yuborish.

Nima uchun kerak?
    4-6-bosqichlar metrikalarni o'lchaydi, lekin ularni ko'rish uchun Phoenix'ni ochish kerak.
    Kechasi Qdrant o'chib qolsa, buni ertalab foydalanuvchi shikoyatidan bilamiz.
    Bu skript muntazam o'zi tekshiradi va muammo chiqsa, telefoningizga xabar yuboradi.

Foydasi:
    - Muammoni foydalanuvchidan oldin bilasiz: servis o'chdi, xato ko'paydi, sifat tushdi
    - Xabar faqat holat O'ZGARGANDA keladi: 🔴 buzildi, 🟢 tuzaldi. Har 5 daqiqada takrorlanmaydi
    - Phoenix'dan tashqarida ishlaydi: Phoenix'ning o'zi o'chsa ham xabar keladi

Natija:
    Terminalda holat jadvali, Telegram'da xabar, results/state.json (oxirgi holat)

Ishga tushirish:
    python Evaluation/Online/07_monitoring_alerts/monitor.py            # bir marta tekshirish
    python Evaluation/Online/07_monitoring_alerts/monitor.py --watch    # har 5 daqiqada, to'xtatish: Ctrl+C
    python Evaluation/Online/07_monitoring_alerts/monitor.py --chat-id  # Telegram chat ID'ni topish
    python Evaluation/Online/07_monitoring_alerts/monitor.py --test     # Telegram'ga sinov xabari
"""

import argparse
import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "04_operational_metrics"), str(HERE.parents[2])]
from config.settings import is_offline  # noqa: E402  .env shu yerda yuklanadi
from metrics_report import ENDPOINT, PROJECT, compute, fetch_cost, fetch_spans, get_json, root_spans, share  # noqa: E402

STATE_FILE = HERE / "results" / "state.json"
TELEGRAM_API = "https://api.telegram.org"


# ---------- 1. O'lchash ----------

def service_ok(url: str) -> bool:
    """Servis 5 soniyada javob berdimi?"""
    try:
        with urllib.request.urlopen(url, timeout=5):
            return True
    except OSError:  # o'chiq, timeout yoki HTTP xato
        return False


def fetch_scores(span_ids: list[str], name: str) -> list[float]:
    """5-6-bosqichlarda savollarga yozilgan baholar (bo'sh ballar tashlab ketiladi)."""
    scores = []
    for i in range(0, len(span_ids), 50):
        query = urllib.parse.urlencode({"span_ids": span_ids[i:i + 50], "include_annotation_names": name,
                                        "limit": 1000}, doseq=True)
        page = get_json(f"{ENDPOINT}/v1/projects/{PROJECT}/span_annotations?{query}")
        scores += [a["result"]["score"] for a in page["data"] if a["result"] and a["result"]["score"] is not None]
    return scores


def measure(hours: float) -> dict:
    """Har bir metrika: (qiymat, nechta savol yoki baho asosida)."""
    spans = fetch_spans(datetime.now(timezone.utc) - timedelta(hours=hours))
    roots = root_spans(spans)
    report = compute(spans, fetch_cost([r["context"]["trace_id"] for r in roots]), hours)
    span_ids = [r["context"]["span_id"] for r in roots]
    faithfulness = fetch_scores(span_ids, "faithfulness")
    ratings = fetch_scores(span_ids, "user_feedback")
    return {
        "latency_p95_s": (round(report["performance"]["latency_ms_p95"] / 1000, 1), len(roots)),
        "error_rate_pct": (report["reliability"]["error_rate_pct"], len(roots)),
        "cost_usd": (report["cost"]["total_usd"], len(roots)),
        "faithfulness": (round(statistics.mean(faithfulness), 2) if faithfulness else 0, len(faithfulness)),
        "dislike_pct": (share(ratings.count(0), len(ratings)), len(ratings)),
    }


# ---------- 2. Chegara bilan solishtirish ----------

def check_services(rules: dict, state: dict, failures_needed: int) -> dict:
    """{nom: (holat, matn)}. Bitta uzilish hali alert emas: ketma-ket failures_needed marta kerak."""
    results = {}
    for name, rule in rules.items():
        if service_ok(rule["url"]):
            state["failures"][name] = 0
            results[name] = ("ok", "ishlayapti")
        else:
            state["failures"][name] = state["failures"].get(name, 0) + 1
            count = state["failures"][name]
            results[name] = ("alert" if count >= failures_needed else "wait", f"javob bermayapti ({count}-marta)")
    return results


def check_metrics(rules: dict, values: dict) -> dict:
    """{nom: (holat, matn)}. Ma'lumot kam bo'lsa "wait": 2 ta savoldan 1 xato = 50%, lekin bu hali muammo emas."""
    results = {}
    for name, rule in rules.items():
        value, count = values[name]
        if count < rule["min_count"]:
            results[name] = ("wait", f"ma'lumot kam: {count} / {rule['min_count']}")
            continue
        broken = value > rule["max"] if "max" in rule else value < rule["min"]
        limit = f"ko'pi bilan {rule['max']}" if "max" in rule else f"kamida {rule['min']}"
        results[name] = ("alert" if broken else "ok", f"{value} (chegara: {limit}, {count} ta asosida)")
    return results


def find_changes(results: dict, old: dict, rules: dict) -> tuple[list[str], dict]:
    """Faqat holati o'zgarganlar uchun xabar. "wait" oldingi holatni o'zgartirmaydi."""
    messages, new = [], dict(old)
    for name, (status, text) in results.items():
        if status == "wait" or status == old.get(name, "ok"):
            continue
        new[name] = status
        if status == "alert":
            messages.append(f"🔴 {name}: {text}\n   Nima qilish kerak: {rules[name]['action']}")
        else:
            messages.append(f"🟢 {name} tuzaldi: {text}")
    return messages, new


# ---------- 3. Telegram ----------

def telegram(method: str, body: dict) -> dict:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN .env faylida yo'q")
    return get_json(f"{TELEGRAM_API}/bot{token}/{method}", body)


def send(text: str) -> bool:
    """Xabar yetib borsa True. Xabarda faqat metrika va holat bor: foydalanuvchi savollari yuborilmaydi."""
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if is_offline() or not os.getenv("TELEGRAM_BOT_TOKEN") or not chat_id:
        print("[telegram] sozlanmagan yoki offline rejim: xabar faqat terminalda")
        return False  # Telegram keyin ulansa, hali tuzalmagan muammo haqida xabar boradi
    try:
        telegram("sendMessage", {"chat_id": chat_id, "text": text})
        print("[telegram] xabar yuborildi")
        return True
    except OSError as error:  # internet yo'q, token yoki chat ID noto'g'ri
        print(f"[telegram] xabar yuborilmadi: {error}")
        return False


def show_chat_id() -> None:
    """Botga yozilgan xabardan chat ID'ni oladi. Xabar hali yo'q bo'lsa, ~1 daqiqa kutadi."""
    bot = telegram("getMe", {"limit": 1})["result"]["username"]
    print(f"Shu botni oching va unga istalgan xabar yozing: https://t.me/{bot}\nKutilmoqda (1 daqiqa)...", flush=True)
    for _ in range(3):
        updates = telegram("getUpdates", {"limit": 100, "timeout": 20})["result"]  # xabar kelguncha 20 s kutadi
        chats = {u["message"]["chat"]["id"] for u in updates if "message" in u}
        if chats:
            for chat in chats:
                print(f"TELEGRAM_CHAT_ID={chat}")
            return
    sys.exit("Xabar kelmadi. Aynan yuqoridagi botga yozganingizni tekshiring (@BotFather'ga emas)")


# ---------- 4. Bitta tekshiruv ----------

def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"status": {}, "failures": {}}


def run_check(config: dict) -> None:
    state = load_state()
    results = check_services(config["services"], state, config["service_failures"])
    if state["failures"].get("phoenix", 0) == 0:  # Phoenix o'chiq bo'lsa, metrikalarni o'qib bo'lmaydi
        try:
            results |= check_metrics(config["metrics"], measure(config["window_hours"]))
        except OSError as error:
            print(f"Metrikalar o'qilmadi, keyingi safar qayta uriniladi: {error}")

    print(f"\n{datetime.now():%Y-%m-%d %H:%M}")
    icons = {"ok": "🟢", "alert": "🔴", "wait": "⚪"}
    for name, (status, text) in results.items():
        print(f"  {icons[status]} {name:15} {text}")

    messages, new_status = find_changes(results, state["status"], config["services"] | config["metrics"])
    if messages:
        text = "TACTIQ monitoring\n\n" + "\n\n".join(messages)
        print("\n" + text)
        if send(text):  # yuborilmasa, holat saqlanmaydi: keyingi tekshiruvda xabar qayta yuboriladi
            state["status"] = new_status
    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true", help="to'xtovsiz kuzatish")
    parser.add_argument("--test", action="store_true", help="Telegram'ga sinov xabari")
    parser.add_argument("--chat-id", action="store_true", help="Telegram chat ID'ni topish")
    args = parser.parse_args()
    config = yaml.safe_load((HERE / "alerts.yaml").read_text(encoding="utf-8"))

    if args.chat_id or args.test:
        if is_offline():
            sys.exit("TACTIQ_OFFLINE=1: Telegram internet talab qiladi")
        try:
            if args.chat_id:
                show_chat_id()
            else:
                telegram("sendMessage", {"chat_id": os.getenv("TELEGRAM_CHAT_ID"), "text": "TACTIQ monitoring: sinov xabari ✅"})
                print("Yuborildi: Telegram'ni tekshiring")
        except (OSError, ValueError) as error:
            sys.exit(f"Telegram ishlamadi: {error}")
        return

    run_check(config)
    while args.watch:
        time.sleep(config["check_every_minutes"] * 60)
        try:
            run_check(config)
        except Exception as error:  # kuzatuvchi bitta kutilmagan xatodan to'xtab qolmasin
            print(f"Tekshiruv xatosi: {type(error).__name__}: {error}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nKuzatuv to'xtatildi")
