[README_3.md](https://github.com/user-attachments/files/35585738/README_3.md)
# ☁️ CloudWatch Mini

This is my final project for the Python course at **ReDI School Munich**.

CloudWatch Mini is a small website monitor that runs in the cloud. Every 5 minutes it checks some websites, saves the results, and sends me a message on Telegram when something changes. It also has a live status page with statistics and charts.

My laptop can be turned off. Everything runs on GitHub's servers.

👉 **Live status page:** https://romalbakhshi.github.io/cloudwatch-mini/

---

## Why I built this

I want to study cloud computing, so I wanted a project that really runs in the cloud and not only on my computer.

Websites go down all the time, and the worst thing for a company is when the customers notice it before they do. Real companies use tools like AWS CloudWatch for this. I wanted to build a small version myself to understand how it works.

---

## What it does

- Checks every website and gives it one of 4 statuses:
  - ✅ **UP**: the website answers with status code 200
  - 🐢 **SLOW**: it answers, but takes more than 2 seconds
  - ⚠️ **PROBLEM**: it answers with an error code, for example 404
  - ❌ **DOWN**: no answer at all (for example a `ConnectionError` or `Timeout`)
- Saves every check with a timestamp in `history.json`
- Sends a Telegram message **only when a status changes** (for example UP → DOWN, or DOWN → UP)
- Builds a live status page with uptime %, average and slowest response time, and an interactive chart for the last 24 hours
- Never crashes when a website is down, because the errors are caught with `try/except`

---

## How it works

```
cron-job.org (every 5 minutes)
        │  POST request to the GitHub API
        ▼
GitHub Actions starts a new Linux server
        │
        ├── monitor.py     → checks the websites, saves history.json, sends Telegram alerts
        ├── build_page.py  → reads history.json and builds the status page
        └── GitHub Pages   → publishes the page on the internet
```

The GitHub Actions server only lives for a few seconds and is deleted after each run. That's why the workflow saves `history.json` back into the repository. Otherwise the history would be lost after every run.

---

## Files

| File | What it does |
|---|---|
| `monitor.py` | Checks the websites, decides the status, saves the history, sends alerts |
| `build_page.py` | Calculates the statistics and builds the HTML status page with the charts |
| `history.json` | All results, saved by the bot after every run |
| `requirements.txt` | The Python packages the server has to install |
| `.github/workflows/monitor.yml` | Tells GitHub what to run and when |
| `.gitignore` | Makes sure secrets and the venv are never uploaded |

The Telegram token and chat ID are **not** in the code. On my computer they are in a `.env` file (which is in `.gitignore`), and in the cloud they are stored in **GitHub Secrets**.

---

## Run it on your own computer

```bash
git clone https://github.com/romalbakhshi/cloudwatch-mini.git
cd cloudwatch-mini
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your own Telegram bot:

```
TELEGRAM_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id
```

Then:

```bash
python monitor.py
python build_page.py
open site/index.html
```

---

## Problems I had and what I learned

**My program crashed when a website didn't exist.**
I learned to read the error from the bottom (`ConnectionError`) and to catch it with `try/except`. A monitor must never crash, because then nobody gets an alert.

**Too many alerts.**
If the monitor sends a message every 5 minutes while a website is down, I would get around 100 messages in one night and stop reading them. This is called *alert fatigue*. Now I only send a message when the status changes. For this I use the history to find the last status of every website.

**Slow results that were my own Wi-Fi.**
Sometimes ReDI and YouTube both took about 3 seconds at the same time. YouTube is one of the fastest websites in the world, so the problem was probably my own internet. This is one reason why monitoring should run in a data center and not on a laptop.

**I accidentally shared a secret.**
I pasted my Telegram token in a chat and later had my GitHub token visible in a screenshot. I deleted both tokens and created new ones. I learned that a leaked secret must be replaced right away, not just hidden.

**GitHub's free timer was not reliable.**
I set the workflow to run every 5 minutes, but for a new repository GitHub sometimes started it only after hours. So I used cron-job.org as an external clock. It sends a request to the GitHub API every 5 minutes. The first time I got **403 Forbidden**, because my token only had *read* access to Actions. With *read and write* access I got **204 No Content**, which means it worked. The token can only start workflows in this one repository (*least privilege*).

**Git conflicts.**
I ran the monitor on my laptop and in the cloud at the same time, and both changed `history.json`. Git refused to push. I learned `git pull`, `git pull --rebase` and `git restore`, and now only the cloud writes the history.

**Two runs at the same time.**
When I started a run by hand at the same minute as the automatic run, the second run could not push the history. I added `concurrency` so only one run happens at a time, and I learned that this kind of problem is called a *race condition*.

---

## What I want to add next

- Keep only the last 7 days of history, so the file doesn't grow forever
- Remove GitHub's own timer and use only cron-job.org, to avoid two runs at the same time
- A list of outages: when a website went down and how long it was down
- Short explanations of errors in the Telegram message

---


## How I worked

I built this project step by step over about one week, using what I learned in the ReDI Python course: variables, lists, dictionaries, functions, loops, `if/else`, `try/except` and working with JSON files.

I used an AI assistant (Claude) as a tutor. It explained new concepts me find bugs.

What I did myself:

- set up the project, the virtual environment and Git on my Mac
- wrote and tested the monitor (`monitor.py`) step by step, and I understand every line
- created the Telegram bot, GitHub Secrets, the GitHub token and the cron-job.org job
- tested and debugged every step by reading the error messages
- solved the Git conflicts, the leaked tokens and the 403 error

What the AI wrote for me:

- the status page with the charts (`build_page.py`)
- the GitHub Actions workflow (`.github/workflows/monitor.yml`)

I added them to my project, tested them and fixed problems with them, and I now how they work.

I can explain every part of this project.
---

**Romal Bakhshi** · ReDI School Munich · Python course
