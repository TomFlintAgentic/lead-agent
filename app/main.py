import os
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import JSONResponse
import openpyxl
from openpyxl import load_workbook

load_dotenv()

app = FastAPI()

PUSHOVER_API_TOKEN = os.getenv("PUSHOVER_API_TOKEN")
PUSHOVER_USER_KEY = os.getenv("PUSHOVER_USER_KEY")
# On Render set this to /data/leads.xlsx (persistent disk mount point)
LEADS_FILE_PATH = os.getenv("LEADS_FILE_PATH", "leads.xlsx")

HEADERS = [
    "Timestamp", "First Name", "Last Name", "Business Name",
    "Sector", "Service Interested In", "Message", "Email", "Mobile",
]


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
    # Pushover notification sent for every new enquiry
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
