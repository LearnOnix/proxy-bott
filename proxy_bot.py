import requests
import os
import threading
from queue import Queue

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
TEST_URL = "http://httpbin.org/ip"
TIMEOUT = 8
THREADS = 100

proxy_queue = Queue()
working_proxies = []
lock = threading.Lock()


def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    })


def fetch_proxies():
    proxies = []

    sources = [
        "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all",
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
        "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    ]

    for src in sources:
        try:
            r = requests.get(src, timeout=10)
            lines = [l.strip() for l in r.text.split("\n") if ":" in l]
            proxies += lines
            print(f"[+] {src.split('/')[2]} → {len(lines)}")
        except Exception as e:
            print(f"[-] fail: {e}")

    # Geonode JSON
    try:
        r = requests.get(
            "https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc",
            timeout=10
        )
        for item in r.json().get("data", []):
            proxies.append(f"{item['ip']}:{item['port']}")
    except Exception as e:
        print(f"[-] geonode fail: {e}")

    return list(set(proxies))


def validate(proxy):
    try:
        r = requests.get(TEST_URL, proxies={
            "http": f"http://{proxy}",
            "https": f"http://{proxy}"
        }, timeout=TIMEOUT)
        if r.status_code == 200:
            with lock:
                working_proxies.append(proxy)
                print(f"[LIVE] {proxy}")
    except:
        pass


def worker():
    while True:
        try:
            proxy = proxy_queue.get_nowait()
        except:
            break
        validate(proxy)


def main():
    send_telegram("🔄 <b>Proxy fetch started...</b>")

    all_proxies = fetch_proxies()
    print(f"\n[*] Total: {len(all_proxies)} — validating...\n")
    send_telegram(f"📦 <b>Fetched:</b> {len(all_proxies)} proxies\n⏳ Validating...")

    for p in all_proxies:
        proxy_queue.put(p)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(THREADS)]
    for t in threads: t.start()
    for t in threads: t.join()

    if not working_proxies:
        send_telegram("❌ <b>0 working proxies this run.</b>")
        return

    # chunks mein bhejo
    chunk_size = 50
    for i in range(0, len(working_proxies), chunk_size):
        chunk = working_proxies[i:i+chunk_size]
        header = f"✅ <b>Working Proxies ({len(working_proxies)} total)</b>\n\n" if i == 0 else f"📄 <b>({i+1}–{min(i+chunk_size, len(working_proxies))})</b>\n\n"
        body = "\n".join(f"<code>{p}</code>" for p in chunk)
        send_telegram(header + body)

    print(f"\n[*] Done. {len(working_proxies)} working proxies sent to Telegram.")


if __name__ == "__main__":
    main()
