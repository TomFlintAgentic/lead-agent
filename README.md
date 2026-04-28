# 🤖 Lead Gen AI Agent

An AI-powered lead qualification agent built with **FastAPI**, **LangGraph**, and **Anthropic Claude**. It automatically classifies inbound customer enquiries by buying intent and sends instant push notifications for high-intent leads.

---

## What it does

When a potential customer submits a contact form, this agent:

1. Receives their name, email and message via a REST API
2. Passes it through a LangGraph pipeline
3. Uses Claude AI to read and classify the message
4. Returns one of four classifications:
   - 🟢 **High-intent buyer** — ready to purchase, urgent language
   - 🟡 **Mid-intent prospect** — interested but researching
   - ⚪ **Low-intent / informational** — just browsing
   - 🔴 **Not a lead** — spam, job applications, off-topic
5. Sends a **Pushover push notification** to your phone if the lead is high-intent

---

## Tech stack

| Tool | Purpose |
|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | REST API framework — receives incoming leads |
| [LangGraph](https://langchain-ai.github.io/langgraph/) | Agent pipeline orchestration |
| [Anthropic Claude](https://www.anthropic.com/) | AI model that classifies the lead |
| [Pydantic](https://docs.pydantic.dev/) | Input validation |
| [Pushover](https://pushover.net/) | Push notifications for high-intent leads |
| [python-dotenv](https://pypi.org/project/python-dotenv/) | Environment variable management |

---

## Project structure

```
Lead-Agent/
├── app/
│   ├── main.py        # FastAPI app — starts server, exposes /qualify endpoint
│   ├── graph.py       # LangGraph pipeline — classify node + notify node
│   └── models.py      # Pydantic model — defines LeadInput schema
├── .env               # API keys (not committed to version control)
├── requirements.txt   # Python dependencies
└── README.md
```

---

## How it works

### The pipeline (graph.py)

LangGraph manages two nodes that run in sequence:

```
[classify_node] → [notify_node]
```

**classify_node** — sends the lead's details to Claude with a system prompt that constrains it to return exactly one of the four classification labels.

**notify_node** — checks if the classification is "High-intent buyer" and if so, fires a Pushover notification to the owner's phone with the lead's full details.

### The API (main.py)

A single POST endpoint at `/qualify` receives the lead, runs it through the graph, and returns the full result including classification.

### Input validation (models.py)

Pydantic validates that every request contains `name`, `email`, and `message` as strings before any AI processing happens.

---

## Getting started

### 1. Clone the repo

```bash
git clone https://gitlab.com/YOUR_USERNAME/lead-agent.git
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

Create a `.env` file in the root directory:

```
ANTHROPIC_API_KEY=your-anthropic-api-key
PUSHOVER_API_TOKEN=your-pushover-api-token
PUSHOVER_USER_KEY=your-pushover-user-key
```

Get your Anthropic API key at [console.anthropic.com](https://console.anthropic.com)

### 5. Run the server

```bash
uvicorn app.main:app --reload
```

### 6. Test it

Open your browser at `http://localhost:8000/docs` to use the interactive API docs.

Or send a request directly:

```bash
curl -X POST http://localhost:8000/qualify \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Smith",
    "email": "jane@company.com",
    "message": "We need 50 seats urgently, can we get a demo this week?"
  }'
```

**Response:**

```json
{
  "name": "Jane Smith",
  "email": "jane@company.com",
  "message": "We need 50 seats urgently, can we get a demo this week?",
  "classification": "High-intent buyer"
}
```

---

## Example classifications

| Message | Classification |
|---|---|
| "We need to buy your product today, can someone call me?" | 🟢 High-intent buyer |
| "How does your pricing compare to competitors?" | 🟡 Mid-intent prospect |
| "Just wondering what your service does" | ⚪ Low-intent / informational |
| "I'm looking for a job, do you have openings?" | 🔴 Not a lead |

---

## Deployment

This agent can be deployed to any cloud platform that supports Python web apps:

- **PythonAnywhere** — upload files directly, no Git required
- **Render** — connect via GitLab, free tier available
- **Railway** — connect via GitLab, simple setup

Once live, the `/qualify` endpoint can be connected to:
- A contact form on any business website
- A Google Business Profile landing page
- A WhatsApp Business account via Twilio

---

## Business use cases

- **Lettings agency** — instantly identify landlords ready to sign vs general enquiries
- **Web design agency** — filter out tyre-kickers, focus on clients with budget
- **Dental practice** — prioritise emergency patients needing same-day appointments

---

## Future improvements

- [ ] Add a draft reply email node based on classification
- [ ] Connect to a CRM (HubSpot, Airtable) to log leads automatically
- [ ] Add a mid-intent follow-up sequence
- [ ] Build a dashboard to visualise lead volume and classifications over time

---

## Author

Built by Tom — AI agent development portfolio project.
