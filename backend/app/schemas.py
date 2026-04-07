from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, Field


class PredictionResponse(BaseModel):
    prediction_id: int
    crop_name: str
    disease_name: str
    confidence: float
    uncertain: bool
    message: str
    health_score: int
    status_label: Literal["Healthy", "Mild Infection", "Moderate Risk", "Severe Damage"]


class PredictionHistoryItem(BaseModel):
    image_name: str
    crop_name: str
    disease_name: str
    confidence: float
    uncertain: bool
    health_score: int
    region: str
    created_at: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: Literal["en", "hi", "ta"] = "en"
    crop_name: str = ""
    disease_name: str = ""
    region: str = ""
    confidence: float | None = None
    health_score: int | None = None
    status_label: str = ""


class ChatResponse(BaseModel):
    answer: str
    language: str


class AdvisoryRequest(BaseModel):
    crop_name: str = Field(min_length=2, max_length=100)
    disease_name: str = Field(min_length=2, max_length=120)
    confidence: float = Field(ge=0.0, le=1.0)
    language: Literal["en", "hi", "ta"] = "en"


class AdvisoryResponse(BaseModel):
    disease_description: str
    causes: List[str]
    organic_treatment: List[str]
    recommended_inputs: List[str]
    preventive_practices: List[str]
    step_by_step_plan: List[str]


class WeatherRiskRequest(BaseModel):
    crop_name: str = Field(min_length=2, max_length=100)
    temperature_c: float
    humidity_percent: float = Field(ge=0, le=100)
    rainfall_mm: float = Field(ge=0)


class WeatherRiskResponse(BaseModel):
    risk_level: Literal["Low", "Moderate", "High"]
    reason: str
    actions: List[str]


class CommunityPostCreate(BaseModel):
    farmer_name: str = Field(min_length=2, max_length=80)
    region: str = Field(min_length=2, max_length=80)
    crop_name: str = Field(min_length=2, max_length=100)
    question: str = Field(min_length=5, max_length=1000)


class CommunityPost(BaseModel):
    id: int
    farmer_name: str
    region: str
    crop_name: str
    question: str
    created_at: str


class GrowthEntryCreate(BaseModel):
    farmer_name: str = Field(min_length=2, max_length=80)
    crop_name: str = Field(min_length=2, max_length=100)
    health_score: int = Field(ge=0, le=100)
    notes: str = Field(default="", max_length=500)


class GrowthEntry(BaseModel):
    id: int
    farmer_name: str
    crop_name: str
    health_score: int
    notes: str
    created_at: str


class AlertItem(BaseModel):
    region: str
    disease_name: str
    occurrences: int
    alert_level: Literal["Watch", "Warning"]


class ReportResponse(BaseModel):
    report_id: int
    report_path: str
    generated_at: datetime


class EducationLiveRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=120)
    language: Literal["en", "hi", "ta"] = "en"
    crop_name: str = ""
    disease_name: str = ""


class EducationLiveResponse(BaseModel):
    topic: str
    language: str
    summary: str
    key_points: List[str]
    generated_at: datetime
