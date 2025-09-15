# Pydantic models for API validation
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

class IntakeResponse(BaseModel):
    """The final response model returned by the /intake endpoint."""
    message: str
    database_record_id: int
    timestamp: datetime
    problem_category: str
    category_confidence: float
    extracted_symptoms: List[Dict[str, Any]]
    full_text: str


class PatientQueryOut(BaseModel):
    id: int
    created_at: datetime
    raw_text: str
    extracted_symptoms: List[Dict[str, Any]]
    problem_category: Optional[str]
    category_confidence: Optional[float]

    class Config:
        from_attributes = True


class PatientQueryList(BaseModel):
    total: int
    items: List[PatientQueryOut]
