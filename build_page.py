import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# HISTORY_FILE  → the file monitor.py writes (our data source)
# PAGE_FILE     → where the web page is written (folder "site", file "index.html")
# LOCAL_TIME    → the cloud server uses UTC; we show times in Munich time
# MAX_POINTS    → how many checks to show in each chart (288 x 5 min = 24 hours)
HISTORY_FILE = "history.json"
PAGE_FILE = Path("site/index.html")
LOCAL_TIME = ZoneInfo("Europe/Berlin")
MAX_POINTS = 288

# STATUS_COLORS → a dictionary: status name → color for the badge
STATUS_COLORS = {
    "UP": "#1f9d55",
    "SLOW": "#d97706",
    "PROBLEM": "#ca8a04",
    "DOWN": "#dc2626",
}


def load_history():
    # same idea as in monitor.py: read the JSON file, or start empty
    try:
        with open(HISTORY_FILE) as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def to_local(text):
    # datetime.fromisoformat → turn text like "2026-11-29T18:05:00" into a real date/time
    # tzinfo is None         → the text has no time zone, so it is UTC (cloud server time)
    # astimezone             → convert it to Munich time
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(LOCAL_TIME)


def group_by_website(history):
    # sites → a dictionary: url → list of all results for that url
    # setdefault(url, []) → "give me the list for this url, or create an empty one"
    sites = {}
    for result in history:
        sites.setdefault(result["url"], []).append(result)
    return sites


def calculate_stats(results):
    # results → all checks of ONE website, oldest first
    # times   → only the checks that HAVE a response time (DOWN has none)
    checks = len(results)
    online = sum(1 for r in results if r["status"] in ("UP", "SLOW"))
    times = [r["seconds"] for r in results if "seconds" in r]

    return {
        "checks": checks,
        "uptime": round(online / checks * 100, 1),
        "average": round(sum(times) / len(times), 2) if times else None,
        "slowest": max(times) if times else None,
        "last": results[-1],
    }


def build_card(number, url, stats):
    # one "card" (a box) per website, as HTML text
    last = stats["last"]
    color = STATUS_COLORS.get(last["status"], "#6b7280")
    last_time = to_local(last["checked_at"]).strftime("%d.%m. %H:%M")

    average = f"{stats['average']} s" if stats["average"] is not None else "–"
    slowest = f"{stats['slowest']} s" if stats["slowest"] is not None else "–"

    return f"""
    <section class="card">
      <div class="head">
        <span class="url">{url}</span>
        <span class="badge" style="background:{color}">{last["status"]}</span>
      </div>
      <div class="stats">
        <div><b>{stats["uptime"]} %</b><span>uptime</span></div>
        <div><b>{average}</b><span>average</span></div>
        <div><b>{slowest}</b><span>slowest</span></div>
        <div><b>{stats["checks"]}</b><span>checks</span></div>
      </div>
      <canvas id="chart-{number}" height="140"></canvas>
      <p class="small">Last check: {last_time}</p>
    </section>"""


def build_chart_script(number, results):
    # labels   → date AND time of each check, like "29.11. 21:10"
    # values   → the response time; None (no answer) becomes a GAP in the chart
    # statuses → UP / SLOW / PROBLEM / DOWN for each check (shown when hovering)
    recent = results[-MAX_POINTS:]
    labels = [to_local(r["checked_at"]).strftime("%d.%m. %H:%M")
              for r in recent]
    values = [r.get("seconds") for r in recent]
    statuses = [r["status"] for r in recent]

    # json.dumps → turn Python lists into JavaScript lists (None becomes null)
    # interaction "index" + intersect false → the tooltip follows the mouse/finger
    #                                         anywhere on the chart, like a trading chart
    # pointHoverRadius → a dot appears on the line at the hovered point
    # callbacks.label  → the tooltip text, like "0.53 s · UP"
    return f"""
    (function () {{
      const statuses = {json.dumps(statuses)};
      new Chart(document.getElementById("chart-{number}"), {{
        type: "line",
        data: {{
          labels: {json.dumps(labels)},
          datasets: [{{ data: {json.dumps(values)}, borderColor: "#2563eb",
                       borderWidth: 2, pointRadius: 0, pointHoverRadius: 5,
                       tension: 0.25 }}]
        }},
        options: {{
          interaction: {{ mode: "index", intersect: false }},
          plugins: {{
            legend: {{ display: false }},
            tooltip: {{
              callbacks: {{
                label: (item) => item.parsed.y + " s · " + statuses[item.dataIndex]
              }}
            }}
          }},
          scales: {{
            y: {{ beginAtZero: true, title: {{ display: true, text: "seconds" }} }},
            x: {{ ticks: {{ maxTicksLimit: 6 }} }}
          }}
        }}
      }});
    }})();"""


PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="60">
  <title>CloudWatch Mini · Status</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body { font-family: -apple-system, system-ui, sans-serif; margin: 0;
           background: #f3f4f6; color: #111827; }
    header { background: #111827; color: white; padding: 20px; }
    header h1 { margin: 0; font-size: 22px; }
    header p { margin: 6px 0 0; color: #9ca3af; font-size: 14px; }
    main { max-width: 900px; margin: 0 auto; padding: 16px; }
    .card { background: white; border-radius: 12px; padding: 16px;
            margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }
    .head { display: flex; justify-content: space-between; align-items: center;
            gap: 8px; }
    .url { font-weight: 600; word-break: break-all; }
    .badge { color: white; border-radius: 999px; padding: 4px 12px;
             font-size: 13px; font-weight: 700; }
    .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
             margin: 14px 0; text-align: center; }
    .stats b { display: block; font-size: 18px; }
    .stats span { color: #6b7280; font-size: 12px; }
    .small { color: #6b7280; font-size: 12px; margin: 8px 0 0; }
  </style>
</head>
<body>
  <header>
    <h1>☁️ CloudWatch Mini</h1>
    <p>Live website monitor · checked every 5 minutes in the cloud · updated {{UPDATED}}</p>
  </header>
  <main>
    {{CARDS}}
  </main>
  <script>
    {{CHARTS}}
  </script>
</body>
</html>
"""


def main():
    history = load_history()
    sites = group_by_website(history)

    cards = []
    charts = []
    # enumerate → gives a number (0, 1, 2, ...) together with each website
    for number, (url, results) in enumerate(sites.items()):
        stats = calculate_stats(results)
        cards.append(build_card(number, url, stats))
        charts.append(build_chart_script(number, results))

    updated = datetime.now(LOCAL_TIME).strftime("%d.%m.%Y %H:%M")

    # .replace("{{CARDS}}", ...) → put our generated HTML into the template
    page = (
        PAGE_TEMPLATE
        .replace("{{UPDATED}}", updated)
        .replace("{{CARDS}}", "".join(cards))
        .replace("{{CHARTS}}", "".join(charts))
    )

    # mkdir(parents=True, exist_ok=True) → create the "site" folder if it doesn't exist
    PAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    PAGE_FILE.write_text(page, encoding="utf-8")
    print("🌐 Status page written to", PAGE_FILE)


# __name__ == "__main__" → only run main() when this file is started directly
if __name__ == "__main__":
    main()
