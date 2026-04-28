import os
import requests
import anthropic
from langgraph.graph import StateGraph
from typing import TypedDict

client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are a lead qualification specialist. Given a lead's name, email, and message,
classify their intent into exactly one of these categories:
- High-intent buyer: Ready to purchase, requesting pricing/demo, or expressing urgency
- Mid-intent prospect: Interested but researching, asking general questions
- Low-intent / informational: Just looking for information, no clear buying signal
- Not a lead: Spam, job applications, or completely off-topic

Respond with ONLY the category name, nothing else."""

class LeadState(TypedDict):
    name: str
    email: str
    message: str
    classification: str

def classify_node(state: LeadState) -> LeadState:
    response = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=64,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Name: {state['name']}\nEmail: {state['email']}\nMessage: {state['message']}"
            }
        ]
    )
    state["classification"] = response.content[0].text.strip()
    return state

def notify_node(state: LeadState) -> LeadState:
    if state["classification"] == "High-intent buyer":
        requests.post("https://api.pushover.net/1/messages.json", data={
            "token": os.getenv("PUSHOVER_API_TOKEN"),
            "user": os.getenv("PUSHOVER_USER_KEY"),
            "title": "🔥 High-Intent Lead",
            "message": (
                f"Name: {state['name']}\n"
                f"Email: {state['email']}\n"
                f"Message: {state['message']}"
            ),
            "priority": 1,
        })
    return state

def build_graph():
    graph = StateGraph(LeadState)
    graph.add_node("classify", classify_node)
    graph.add_node("notify", notify_node)
    graph.set_entry_point("classify")
    graph.add_edge("classify", "notify")
    return graph.compile()