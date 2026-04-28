from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from app.models import LeadInput
from app.graph import build_graph

app = FastAPI()
graph = build_graph()

@app.post("/qualify")
def qualify(lead: LeadInput):
    result = graph.invoke({
        "name":lead.name,
        "email":lead.email,
        "message":lead.message,
        "classification":""
    })
    return result