import os
import requests
import anthropic
from datetime import datetime, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
import openpyxl
from openpyxl import load_workbook

load_dotenv()

app = FastAPI()

PUSHOVER_API_TOKEN = os.getenv("PUSHOVER_API_TOKEN")
PUSHOVER_USER_KEY = os.getenv("PUSHOVER_USER_KEY")
# On Render set this to /data/leads.xlsx (persistent disk mount point)
LEADS_FILE_PATH = os.getenv("LEADS_FILE_PATH", "leads.xlsx")
# Secret token to protect the leads download endpoint
DOWNLOAD_TOKEN = os.getenv("DOWNLOAD_TOKEN")

HEADERS = [
    "Timestamp", "First Name", "Last Name", "Business Name",
    "Sector", "Service Interested In", "Message", "Email", "Mobile",
]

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


def is_spam(message: str, business_name: str = "") -> bool:
    """Returns True if the submission looks like spam, False if it's a genuine lead."""
    response = ai_client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=10,
        system=SPAM_FILTER_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Business: {business_name}\nMessage: {message}"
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
        data["first_name"],
        data["last_name"],
        data["business_name"],
        data["sector"],
        data["service"],
        data["message"],
        data["email"],
        data["mobile"],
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
                f"{data['first_name']}\n"
                f"{data['last_name']}\n"
                f"{data['email']}\n"
                f"{data['message']}"
            ),
        },
        timeout=5,
    )


@app.post("/submit")
def submit(
    first_name: str = Form(...),
    last_name: str = Form(...),
    business_name: str = Form(...),
    sector: str = Form(...),
    service: str = Form(...),
    message: str = Form(...),
    email: str = Form(...),
    mobile: str = Form(...),
):
    data = {
        "first_name": first_name,
        "last_name": last_name,
        "business_name": business_name,
        "sector": sector,
        "service": service,
        "message": message,
        "email": email,
        "mobile": mobile,
    }

    # Run spam filter — silently discard if spam, no log or notification
    try:
        if is_spam(message, business_name):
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
