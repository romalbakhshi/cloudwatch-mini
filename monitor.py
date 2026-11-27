import json
import os
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

HISTORY_FILE = "history.json"
SLOW_SECONDS = 2

websites = [
    "https://www.redi-school.org",
    "https://www.youtube.com",
    "https://www.redi-school.org/abcxyz123",
    "https://www.this-site-does-not-exist-12345.com",
]


def check_website(url):
    now = datetime.now().isoformat(timespec="seconds")
    result = {"url": url, "checked_at": now}

    try:
        response = requests.get(url, timeout=10)
        result["status_code"] = response.status_code
        result["seconds"] = round(response.elapsed.total_seconds(), 2)

        if response.status_code != 200:
            result["status"] = "PROBLEM"
        elif result["seconds"] > SLOW_SECONDS:
            result["status"] = "SLOW"
        else:
            result["status"] = "UP"

    except requests.exceptions.RequestException as error:
        result["status"] = "DOWN"
        result["error"] = type(error).__name__

    return result


def load_history():
    try:
        with open(HISTORY_FILE) as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def save_history(history):
    with open(HISTORY_FILE, "w") as file:
        json.dump(history, file, indent=2)


def get_last_status(history, url):
    for result in reversed(history):
        if result["url"] == url:
            return result["status"]
    return "UP"


def describe(result):
    url = result["url"]
    status = result["status"]

    if status == "UP":
        return f"✅ RECOVERED: {url} is UP again"
    elif status == "SLOW":
        return f"🐢 SLOW: {url} ({result['seconds']} seconds)"
    elif status == "PROBLEM":
        return f"⚠️ PROBLEM: {url} (status {result['status_code']})"
    else:
        return f"❌ DOWN: {url} ({result['error']})"


def build_alert(changes):
    lines = ["📣 CloudWatch Mini update", ""]
    for result in changes:
        lines.append(describe(result))
    return "\n".join(lines)


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(
            url, data={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=10)
    except requests.exceptions.RequestException:
        print("⚠️ Could not send Telegram message")


history = load_history()

print("🔍 Checking", len(websites), "websites...\n")

results = []
changes = []

for url in websites:
    result = check_website(url)
    results.append(result)
    print(result)

    last_status = get_last_status(history, url)
    if result["status"] != last_status:
        changes.append(result)

history.extend(results)
save_history(history)
print("\n💾 Saved", len(results), "results to", HISTORY_FILE)

if changes:
    send_telegram(build_alert(changes))
    print("📱 Alert sent:", len(changes), "change(s)")
else:
    print("🔕 No changes, no alert")
