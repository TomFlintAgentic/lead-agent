from pydantic import BaseModel

class LeadInput(BaseModel):
    name: str
    email: str
    message: str