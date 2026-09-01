import os
import requests
import anthropic
from datetime import datetime, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import openpyxl
from openpyxl import load_workbook

load_dotenv()

app = FastAPI()

# Allow the Carrd site to POST to this API from the browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://www.flintagentic.co.uk", "https://flintagentic.co.uk"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

PUSHOVER_API_TOKEN = os.getenv("PUSHOVER_API_TOKEN")
PUSHOVER_USER_KEY = os.getenv("PUSHOVER_USER_KEY")
# On Render set this to /data/leads.xlsx (persistent disk mount point)
LEADS_FILE_PATH = os.getenv("LEADS_FILE_PATH", "leads.xlsx")
# Secret token to protect the leads download endpoint
DOWNLOAD_TOKEN = os.getenv("DOWNLOAD_TOKEN")

# Updated columns to match simplified Carrd form (Name, Email, Message only)
HEADERS = ["Timestamp", "Name", "Email", "Message"]

# Anthropic client for spam filtering
ai_client = anthropic.Anthropic()

SPAM_FILTER_PROMPT = """You are a spam filter for FlintAgentic, an AI automation agency for small businesses.

Classify the following form submission as either "spam" or "genuine".

SPAM includes:
- Outbound sales pitches (people trying to sell their own services such as web design, SEO, development, marketing, etc.)
- Job applications or requests for employment
- Off-topic messages unrelated to enquiring about AI automation services

GENUINE includes:
- Small business owners interested in AI automation, lead capture, or enquiry handling
- Questions about FlintAgentic's services, pricing, or capabilities
- Businesses wanting a demo or consultation

Respond with ONLY one word: spam or genuine"""


def is_spam(message: str) -> bool:
    """Returns True if the submission looks like spam, False if it's a genuine lead."""
    response = ai_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        system=SPAM_FILTER_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Message: {message}"
            }
        ]
    )
    result = response.content[0].text.strip().lower()
    return result == "spam"


def get_or_create_workbook():
    if os.path.exists(LEADS_FILE_PATH):
        return load_workbook(LEADS_FILE_PATH)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.append(HEADERS)
    return wb


def log_to_excel(data: dict):
    wb = get_or_create_workbook()
    ws = wb.active
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    ws.append([
        timestamp,
        data["name"],
        data["email"],
        data["message"],
    ])
    wb.save(LEADS_FILE_PATH)


def send_pushover(data: dict):
    # Pushover notification sent for every genuine new enquiry
    requests.post(
        "https://api.pushover.net/1/messages.json",
        data={
            "token": PUSHOVER_API_TOKEN,
            "user": PUSHOVER_USER_KEY,
            "title": "New Enquiry",
            "message": (
                f"{data['name']}\n"
                f"{data['email']}\n"
                f"{data['message']}"
            ),
        },
        timeout=5,
    )


@app.post("/submit")
def submit(
    name: str = Form(...),
    email: str = Form(...),
    message: str = Form(...),
):
    data = {
        "name": name,
        "email": email,
        "message": message,
    }

    # Run spam filter — silently discard if spam, no log or notification
    try:
        if is_spam(message):
            return JSONResponse(content={"status": "ok"})
    except Exception:
        # If spam filter fails, let the lead through rather than lose it
        pass

    # Log to Excel — if this fails the lead is not captured, return 500
    try:
        log_to_excel(data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log lead: {e}")

    # Pushover — failure here does not block the success response
    try:
        send_pushover(data)
    except Exception:
        pass

    return JSONResponse(content={"status": "ok"})


@app.get("/download-leads")
def download_leads(token: str = Query(...)):
    # Check the token matches the secret set in environment variables
    if token != DOWNLOAD_TOKEN:
        raise HTTPException(status_code=403, detail="Forbidden")
    if not os.path.exists(LEADS_FILE_PATH):
        raise HTTPException(status_code=404, detail="No leads file found yet")
    return FileResponse(
        LEADS_FILE_PATH,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="leads.xlsx"
    )


@app.get("/reset-leads")
def reset_leads(token: str = Query(...)):
    # Check the token matches the secret set in environment variables
    if token != DOWNLOAD_TOKEN:
        raise HTTPException(status_code=403, detail="Forbidden")
    if os.path.exists(LEADS_FILE_PATH):
        os.remove(LEADS_FILE_PATH)
    return JSONResponse(content={"status": "leads file cleared"})
