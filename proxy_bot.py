import requests
import os
import threading
import time
import random
from queue import Queue
from datetime import datetime, timezone, timedelta

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
TIMEOUT = 8
THREADS = 150
IST = timezone(timedelta(hours=5, minutes=30))

proxy_queue = Queue()
working_proxies = []
lock = threading.Lock()

TEST_URLS = [
    "http://httpbin.org/ip",
    "http://ip-api.com/json",
    "http://checkip.amazonaws.com",
]

HEADERS_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/119.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; rv:120.0) Gecko/20100101 Firefox/120.0",
]

SOURCES = [
    ("ProxyScrape",    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all"),
    ("ProxyScrape·S",  "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks5&timeout=5000&country=all"),
    ("TheSpeedX·H",   "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt"),
    ("TheSpeedX·S4",  "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt"),
    ("TheSpeedX·S5",  "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt"),
    ("clarketm",      "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt"),
    ("monosans·H",    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt"),
    ("monosans·S4",   "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt"),
    ("monosans·S5",   "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt"),
    ("jetkai·H",      "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt"),
    ("jetkai·S4",     "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks4.txt"),
    ("jetkai·S5",     "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks5.txt"),
    ("hookzof",       "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt"),
    ("roosterkid",    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt"),
    ("ALIILAPRO",     "https://raw.githubusercontent.com/ALIILAPRO/Proxy/main/http.txt"),
    ("Anonym0usWork", "https://raw.githubusercontent.com/Anonym0usWork1221/Free-Proxies/main/proxy_files/http_proxies.txt"),
    ("mmpx12",        "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt"),
    ("sunny9577",     "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/proxies.txt"),
    ("ShiftyTR",      "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt"),
    ("UserR00T",      "https://raw.githubusercontent.com/UserR00T/proxy-list/main/online/http.txt"),
]


# ══════════════════════════════════════════════════
#   TELEGRAM ENGINE
# ══════════════════════════════════════════════════

def _post(endpoint: str, payload: dict):
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/{endpoint}",
            json=payload, timeout=10
        )
        return r.json()
    except Exception as e:
        print(f"[tg·{endpoint}] {e}")
        return {}


def send(text: str, markup: dict = None) -> int:
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    if markup:
        payload["reply_markup"] = markup
    res = _post("sendMessage", payload)
    return res.get("result", {}).get("message_id", -1)


def edit(msg_id: int, text: str, markup: dict = None):
    payload = {"chat_id": CHAT_ID, "message_id": msg_id, "text": text, "parse_mode": "HTML"}
    if markup:
        payload["reply_markup"] = markup
    _post("editMessageText", payload)


def send_doc(filename: str, content: str, caption: str = ""):
    files = {"document": (filename, content.encode(), "text/plain")}
    data = {"chat_id": CHAT_ID, "caption": caption, "parse_mode": "HTML"}
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument",
            files=files, data=data, timeout=15
        )
    except Exception as e:
        print(f"[send_doc] {e}")


# ══════════════════════════════════════════════════
#   FETCH ENGINE
# ══════════════════════════════════════════════════

def fetch_proxies():
    proxies = []
    stats = {}

    for name, url in SOURCES:
        try:
            r = requests.get(url, timeout=12, headers={"User-Agent": random.choice(HEADERS_POOL)})
            lines = [l.strip() for l in r.text.splitlines() if ":" in l and l.strip()]
            proxies += lines
            stats[name] = len(lines)
            print(f"[+] {name} → {len(lines)}")
        except Exception as e:
            stats[name] = 0
            print(f"[-] {name} → fail")

    # Geonode — JSON API, page 1 & 2
    for page in range(1, 3):
        try:
            r = requests.get(
                f"https://proxylist.geonode.com/api/proxy-list?limit=500&page={page}&sort_by=lastChecked&sort_type=desc",
                timeout=12
            )
            batch = [f"{i['ip']}:{i['port']}" for i in r.json().get("data", [])]
            proxies += batch
            key = f"Geonode·p{page}"
            stats[key] = len(batch)
            print(f"[+] {key} → {len(batch)}")
        except Exception as e:
            stats[f"Geonode·p{page}"] = 0

    # ProxyDB scrape
    try:
        r = requests.get("https://proxydb.net/?protocol=http&limit=100", timeout=12,
                         headers={"User-Agent": random.choice(HEADERS_POOL)})
        import re
        found = re.findall(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}:\d{2,5}', r.text)
        proxies += found
        stats["ProxyDB"] = len(found)
        print(f"[+] ProxyDB → {len(found)}")
    except:
        stats["ProxyDB"] = 0

    return list(set(proxies)), stats


# ══════════════════════════════════════════════════
#   VALIDATE ENGINE
# ══════════════════════════════════════════════════

def validate(proxy: str):
    test_url = random.choice(TEST_URLS)
    start = time.time()
    try:
        r = requests.get(
            test_url,
            proxies={"http": f"http://{proxy}", "https": f"http://{proxy}"},
            headers={"User-Agent": random.choice(HEADERS_POOL)},
            timeout=TIMEOUT
        )
        if r.status_code == 200:
            latency = round((time.time() - start) * 1000)
            with lock:
                working_proxies.append((proxy, latency))
                print(f"[LIVE] {proxy}  {latency}ms")
    except:
        pass


def worker():
    while True:
        try:
            proxy = proxy_queue.get_nowait()
        except:
            break
        validate(proxy)


# ══════════════════════════════════════════════════
#   UTILS
# ══════════════════════════════════════════════════

def speed_tag(ms: int) -> str:
    if ms < 1000: return "⚡ Fast"
    if ms < 3000: return "🟡 Mid"
    return "🔴 Slow"


def next_run_ist() -> str:
    now = datetime.now(IST)
    nxt = now.replace(second=0, microsecond=0)
    if now.minute < 30:
        nxt = nxt.replace(minute=30)
    else:
        nxt = (nxt + timedelta(hours=1)).replace(minute=0)
    return nxt.strftime("%I:%M %p IST")


def bar(value: int, total: int, length: int = 10) -> str:
    filled = round((value / total) * length) if total else 0
    return "█" * filled + "░" * (length - filled)


def format_sources(stats: dict) -> str:
    lines = []
    for name, count in stats.items():
        icon = "🟢" if count > 0 else "🔴"
        lines.append(f"  {icon} <code>{name:<18}</code> <b>{count}</b>")
    return "\n".join(lines)


# ══════════════════════════════════════════════════
#   MAIN
# ══════════════════════════════════════════════════

def main():
    t0 = time.time()
    now_str = datetime.now(IST).strftime("%d %b %Y  •  %I:%M:%S %p IST")

    # ── Boot card ──
    boot_msg = (
        "╔══════════════════════════════╗\n"
        "║  🛰  <b>PROXY HUNTER</b>  ·  <code>v3.0</code>     ║\n"
        "║  <i>2026 Edition  •  Multi-Source</i>  ║\n"
        "╚══════════════════════════════╝\n\n"
        f"🕰  <b>Started</b>  ›  <code>{now_str}</code>\n"
        "⚙️  <b>Phase 1</b>  ›  Scanning sources...\n\n"
        "▸ Threads    <code>150</code>\n"
        "▸ Sources    <code>22</code>\n"
        "▸ Timeout    <code>8s</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    card_id = send(boot_msg)

    # ── Fetch ──
    all_proxies, stats = fetch_proxies()
    total_raw = len(all_proxies)
    source_block = format_sources(stats)

    edit(card_id,
        "╔══════════════════════════════╗\n"
        "║  🛰  <b>PROXY HUNTER</b>  ·  <code>v3.0</code>     ║\n"
        "║  <i>2026 Edition  •  Multi-Source</i>  ║\n"
        "╚══════════════════════════════╝\n\n"
        f"🕰  <code>{now_str}</code>\n"
        f"⚙️  <b>Phase 2</b>  ›  Validating <code>{total_raw:,}</code> proxies...\n\n"
        f"📡  <b>Source Report</b>\n{source_block}\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )

    # ── Validate ──
    for p in all_proxies:
        proxy_queue.put(p)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(THREADS)]
    for t in threads: t.start()
    for t in threads: t.join()

    elapsed = round(time.time() - t0, 1)
    total_live = len(working_proxies)
    hit_rate = round((total_live / total_raw) * 100, 2) if total_raw else 0

    # sort by latency
    working_proxies.sort(key=lambda x: x[1])

    avg_lat = round(sum(x[1] for x in working_proxies) / total_live) if total_live else 0
    fast_count = sum(1 for _, ms in working_proxies if ms < 1000)

    # ── Zero result ──
    if total_live == 0:
        edit(card_id,
            "╔══════════════════════════════╗\n"
            "║  🛰  <b>PROXY HUNTER</b>  ·  <code>v3.0</code>     ║\n"
            "╚══════════════════════════════╝\n\n"
            f"🕰  <code>{now_str}</code>\n\n"
            "❌  <b>No working proxies found</b>\n\n"
            f"🔍  Scanned   <code>{total_raw:,}</code>\n"
            f"⏱  Elapsed   <code>{elapsed}s</code>\n\n"
            f"⏭  <b>Next run</b>  ›  <code>{next_run_ist()}</code>\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            markup={"inline_keyboard": [[
                {"text": f"⏭ Next · {next_run_ist()}", "callback_data": "next"},
            ]]}
        )
        return

    progress_bar = bar(total_live, total_raw, 12)

    # ── Final summary card ──
    summary = (
        "╔══════════════════════════════╗\n"
        "║  🛰  <b>PROXY HUNTER</b>  ·  <code>v3.0</code>     ║\n"
        "║  <i>2026 Edition  •  Multi-Source</i>  ║\n"
        "╚══════════════════════════════╝\n\n"
        f"🕰  <code>{now_str}</code>\n\n"
        "┌──────── <b>RESULTS</b> ────────┐\n"
        f"  ✅  <b>Live</b>        <code>{total_live:>6,}</code>\n"
        f"  🔍  <b>Scanned</b>    <code>{total_raw:>6,}</code>\n"
        f"  🎯  <b>Hit Rate</b>   <code>{hit_rate:>5}%</code>\n"
        f"  ⚡  <b>Fast</b>       <code>{fast_count:>6}</code>  <i>(&lt;1s)</i>\n"
        f"  📶  <b>Avg Ping</b>   <code>{avg_lat:>4}ms</code>\n"
        f"  ⏱  <b>Elapsed</b>    <code>{elapsed:>5}s</code>\n"
        "└──────────────────────────┘\n\n"
        f"<b>Progress</b>  [{progress_bar}]  <code>{hit_rate}%</code>\n\n"
        f"📡  <b>Sources active</b>  ›  <code>{sum(1 for v in stats.values() if v > 0)}/{len(stats)}</code>\n\n"
        f"⏭  <b>Next run</b>  ›  <code>{next_run_ist()}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )

    summary_btns = {"inline_keyboard": [[
        {"text": f"✅ {total_live} Live Proxies", "callback_data": "live"},
        {"text": f"⚡ {fast_count} Fast", "callback_data": "fast"},
    ], [
        {"text": f"⏭ Next Run · {next_run_ist()}", "callback_data": "next"},
        {"text": f"🎯 Hit Rate · {hit_rate}%", "callback_data": "hit"},
    ]]}

    edit(card_id, summary, markup=summary_btns)

    # ── Send .txt file (full list) ──
    file_content = "\n".join(p for p, _ in working_proxies)
    file_caption = (
        f"📦  <b>Full Proxy List</b>  ›  <code>{total_live}</code> proxies\n"
        f"🕰  <code>{now_str}</code>\n"
        f"⚡  Sorted by latency (fastest first)"
    )
    send_doc(
        filename=f"proxies_{datetime.now(IST).strftime('%Y%m%d_%H%M')}.txt",
        content=file_content,
        caption=file_caption
    )

    # ── Chunked proxy messages ──
    chunk_size = 40
    total_pages = -(-total_live // chunk_size)

    for i in range(0, total_live, chunk_size):
        chunk = working_proxies[i:i + chunk_size]
        page = (i // chunk_size) + 1

        header = (
            f"📋  <b>Proxy List</b>  ·  Page <code>{page}/{total_pages}</code>\n"
            f"⚡ Fast  🟡 Mid  🔴 Slow\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        )

        rows = []
        for proxy, ms in chunk:
            tag = speed_tag(ms)
            rows.append(f"<code>{proxy:<25}</code>  {tag}  <code>{ms}ms</code>")

        nav = {"inline_keyboard": [[
            {"text": f"📄 {page}/{total_pages}", "callback_data": f"p{page}"},
            {"text": f"⚡ {sum(1 for _, ms in chunk if ms < 1000)} fast here", "callback_data": "fast_here"},
        ]]}

        send(header + "\n".join(rows), markup=nav)
        time.sleep(0.3)

    print(f"\n[*] Complete — {total_live} proxies → Telegram  ({elapsed}s)")


if __name__ == "__main__":
    main()
