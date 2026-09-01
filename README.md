# 🤖 Lead Gen Agent

A small FastAPI service that receives enquiries from the contact form on [flintagentic.co.uk](https://flintagentic.co.uk), filters out spam with Claude, logs genuine leads to an Excel file, and sends a push notification to your phone.

---

## What it does

When someone submits the contact form, the agent:

1. Receives their name, email and message via a form POST
2. Asks **Claude Haiku** to classify the message as `spam` or `genuine`
3. If spam, silently discards it — no log, no notification
4. If genuine, appends a row to `leads.xlsx` (Timestamp, Name, Email, Message)
5. Sends a **Pushover** push notification to your phone with the lead's details
6. Lets you download or reset the spreadsheet at any time via two token-protected endpoints

No database, no dashboard — just a form, a filter, a spreadsheet, and a phone alert.

---

## Tech stack

| Tool | Purpose |
|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | REST API framework — receives incoming leads |
| [Anthropic Claude](https://www.anthropic.com/) (Haiku) | Classifies each submission as spam or genuine |
| [openpyxl](https://openpyxl.readthedocs.io/) | Reads/writes `leads.xlsx` as the lead log |
| [Pushover](https://pushover.net/) | Push notification for every genuine enquiry |
| [python-dotenv](https://pypi.org/project/python-dotenv/) | Environment variable management (local dev) |

---

## Project structure

```
lead-agent/
├── app/
│   └── main.py        # FastAPI app — /submit, /download-leads, /reset-leads
├── .env.example        # Template for local environment variables
├── Procfile             # Start command for deployment
├── requirements.txt   # Python dependencies
└── README.md
```

---

## Endpoints (app/main.py)

### `POST /submit`
Receives `name`, `email`, `message` as form fields from the Carrd contact form. Runs the spam filter, logs genuine leads to Excel, and fires a Pushover notification. Always returns `{"status": "ok"}` so the form doesn't reveal whether a submission was flagged as spam.

### `GET /download-leads?token=...`
Downloads the current `leads.xlsx`. Requires `token` to match the `DOWNLOAD_TOKEN` environment variable, or returns `403 Forbidden`.

### `GET /reset-leads?token=...`
Deletes `leads.xlsx` (protected by the same `DOWNLOAD_TOKEN`). The next genuine enquiry recreates the file fresh with just the header row. Use this to clear out old leads and start over.

---

## Spam filtering

Every submission is sent to `claude-haiku-4-5-20251001` with a system prompt describing what counts as spam (outbound sales pitches, job applications, off-topic messages) versus genuine (small business owners asking about FlintAgentic's services). Claude replies with a single word, `spam` or `genuine`. If the spam check itself fails (e.g. API outage), the lead is let through rather than lost.

---

## Getting started

### 1. Clone the repo

```bash
git clone https://github.com/TomFlintAgentic/lead-agent.git
cd lead-agent
```

### 2. Create a virtual environment

```bash
python -m venv venv
venv/Scripts/activate      # Windows
source venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Copy `.env.example` to `.env` and fill in your own values:

```
ANTHROPIC_API_KEY=your-anthropic-api-key
PUSHOVER_API_TOKEN=your-pushover-api-token
PUSHOVER_USER_KEY=your-pushover-user-key
LEADS_FILE_PATH=leads.xlsx
DOWNLOAD_TOKEN=choose-a-secret-string
```

Get your Anthropic API key at [console.anthropic.com](https://console.anthropic.com).

### 5. Run the server

```bash
uvicorn app.main:app --reload
```

### 6. Test it

```bash
curl -X POST http://localhost:8000/submit \
  -F "name=Jane Smith" \
  -F "email=jane@company.com" \
  -F "message=Can I get a demo of your AI automation service?"
```

Then download the spreadsheet:

```
http://localhost:8000/download-leads?token=choose-a-secret-string
```

---

## Deployment

Deployed on [Render](https://render.com) as a web service, connected to this repo with Auto-Deploy on commit to `master`. `leads.xlsx` is written to `/data/leads.xlsx`, a Render **persistent disk** mounted at `/data` — so leads survive redeploys and restarts (set `LEADS_FILE_PATH=/data/leads.xlsx` in the Render environment for this to apply).

---

## Future improvements

- [ ] Swap the Excel file for a proper database (e.g. Postgres) once lead volume grows
- [ ] Add a simple admin dashboard instead of downloading a spreadsheet
- [ ] Log spam messages to a separate sheet to sanity-check the filter isn't too aggressive
- [ ] Replace the URL token with proper login-based authentication if anyone else needs access

---

## Author

Built by Tom — AI agent development portfolio project.
