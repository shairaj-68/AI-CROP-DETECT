from pathlib import Path
from typing import Annotated
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ai_assistant import AIAssistant
from app.config import ALLOWED_EXTENSIONS, FRONTEND_ORIGIN, REPORTS_DIR
from app.database import (
    add_community_post,
    add_growth_entry,
    fetch_community_posts,
    fetch_growth_entries,
    fetch_history,
    fetch_prediction_by_id,
    init_db,
    insert_prediction,
    insert_report,
    outbreak_summary,
)
from app.inference import InferenceService
from app.reporting import build_damage_report
from app.schemas import (
    AdvisoryRequest,
    AdvisoryResponse,
    AlertItem,
    ChatRequest,
    ChatResponse,
    CommunityPost,
    CommunityPostCreate,
    GrowthEntry,
    GrowthEntryCreate,
    PredictionHistoryItem,
    PredictionResponse,
    ReportResponse,
    EducationLiveRequest,
    EducationLiveResponse,
    WeatherRiskRequest,
    WeatherRiskResponse,
)


app = FastAPI(title="Crop Disease Detection API", version="1.0.0")
app.mount("/dataset", StaticFiles(directory=str(Path(__file__).resolve().parent.parent)), name="dataset")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

inference_service = InferenceService()
ai_assistant = AIAssistant()


def compute_health_score(confidence: float, disease_name: str) -> int:
    score = int(round(confidence * 100))
    if disease_name.lower() != "healthy":
        score = max(0, score - 25)
    return score


def status_label(score: int) -> str:
    if score >= 90:
        return "Healthy"
    if score >= 60:
        return "Mild Infection"
    if score >= 30:
        return "Moderate Risk"
    return "Severe Damage"


@app.on_event("startup")
def on_startup():
    init_db()
    try:
        inference_service.load()
    except Exception as exc:
        inference_service.ready = False
        inference_service.load_error = str(exc)


@app.get("/")
def home():
    return {
        "name": "AI Smart Agriculture Platform API",
        "model_ready": inference_service.ready,
        "docs": "/docs",
    }


@app.get("/api/history", response_model=list[PredictionHistoryItem])
def history(limit: Annotated[int, Query(ge=1, le=1000)] = 100):
    return fetch_history(limit=limit)


@app.post(
    "/api/predict",
    response_model=PredictionResponse,
    responses={
        400: {"description": "Unsupported file format"},
        503: {"description": "Model not ready"},
        500: {"description": "Prediction failed"},
    },
)
async def predict(file: Annotated[UploadFile, File(...)], region: str = "Unknown"):
    if not inference_service.ready:
        raise HTTPException(
            status_code=503,
            detail=f"Model not ready: {inference_service.load_error or 'train/export model first'}",
        )

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    try:
        content = await file.read()
        result = inference_service.predict(content)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    health_score = compute_health_score(result["confidence"], result["disease_name"])
    prediction_id = insert_prediction(
        image_name=file.filename or "unknown",
        crop_name=result["crop_name"],
        disease_name=result["disease_name"],
        confidence=result["confidence"],
        uncertain=result["uncertain"],
        health_score=health_score,
        region=region,
    )

    return PredictionResponse(
        prediction_id=prediction_id,
        **result,
        health_score=health_score,
        status_label=status_label(health_score),
    )


@app.post("/predict", response_model=PredictionResponse)
async def predict_legacy(file: Annotated[UploadFile, File(...)], region: str = "Unknown"):
    return await predict(file=file, region=region)


@app.post("/api/advisory", response_model=AdvisoryResponse)
async def advisory(payload: AdvisoryRequest):
    data = await ai_assistant.advisory(
        crop_name=payload.crop_name,
        disease_name=payload.disease_name,
        confidence=payload.confidence,
        language=payload.language,
    )
    return AdvisoryResponse(**data)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    answer = await ai_assistant.chat(
        payload.question,
        payload.language,
        {
            "crop_name": payload.crop_name,
            "disease_name": payload.disease_name,
            "region": payload.region,
            "confidence": payload.confidence,
            "health_score": payload.health_score,
            "status_label": payload.status_label,
        },
    )
    return ChatResponse(answer=answer, language=payload.language)


@app.post("/api/weather-risk", response_model=WeatherRiskResponse)
def weather_risk(payload: WeatherRiskRequest):
    score = 0
    reasons = []
    if payload.humidity_percent > 80:
        score += 2
        reasons.append("Very high humidity increases fungal growth risk")
    if payload.rainfall_mm > 20:
        score += 1
        reasons.append("Recent rainfall can spread pathogens")
    if 20 <= payload.temperature_c <= 32:
        score += 1
        reasons.append("Temperature range is favorable for many crop diseases")

    if score >= 3:
        risk_level = "High"
    elif score >= 2:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    actions = [
        "Inspect lower leaves every morning",
        "Avoid overhead irrigation late evening",
        "Apply preventive bio-fungicide if symptoms appear",
    ]
    return WeatherRiskResponse(risk_level=risk_level, reason="; ".join(reasons) or "Stable weather", actions=actions)


@app.get("/api/alerts", response_model=list[AlertItem])
def alerts(min_count: Annotated[int, Query(ge=2, le=50)] = 3):
    rows = outbreak_summary(min_count=min_count)
    return [
        AlertItem(
            region=row["region"],
            disease_name=row["disease_name"],
            occurrences=row["occurrences"],
            alert_level="Warning" if row["occurrences"] >= (min_count + 2) else "Watch",
        )
        for row in rows
    ]


@app.post("/api/community", response_model=CommunityPost, responses={500: {"description": "Failed to create post"}})
def create_community_post(payload: CommunityPostCreate):
    _ = add_community_post(
        farmer_name=payload.farmer_name,
        region=payload.region,
        crop_name=payload.crop_name,
        question=payload.question,
    )
    posts = fetch_community_posts(limit=1)
    if posts:
        return CommunityPost(**posts[0])
    raise HTTPException(status_code=500, detail="Failed to create post")


@app.get("/api/community", response_model=list[CommunityPost])
def list_community_posts(limit: Annotated[int, Query(ge=1, le=200)] = 30):
    return fetch_community_posts(limit=limit)


@app.post("/api/growth", response_model=GrowthEntry, responses={500: {"description": "Failed to save growth entry"}})
def create_growth_entry(payload: GrowthEntryCreate):
    _ = add_growth_entry(
        farmer_name=payload.farmer_name,
        crop_name=payload.crop_name,
        health_score=payload.health_score,
        notes=payload.notes,
    )
    rows = fetch_growth_entries(crop_name=payload.crop_name, limit=1)
    if rows:
        return GrowthEntry(**rows[0])
    raise HTTPException(status_code=500, detail="Failed to save growth entry")


@app.get("/api/growth", response_model=list[GrowthEntry])
def list_growth_entries(crop_name: str | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 100):
    return fetch_growth_entries(crop_name=crop_name, limit=limit)


@app.post("/api/reports/{prediction_id}", response_model=ReportResponse, responses={404: {"description": "Prediction not found"}})
def generate_report(prediction_id: int):
    prediction = fetch_prediction_by_id(prediction_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")

    now_utc = datetime.now(timezone.utc)
    report_name = f"damage_report_{prediction_id}_{now_utc.strftime('%Y%m%d%H%M%S')}.pdf"
    output_path = REPORTS_DIR / report_name
    build_damage_report(output_path, prediction)
    report_id = insert_report(prediction_id=prediction_id, report_path=str(output_path))

    return ReportResponse(report_id=report_id, report_path=str(output_path), generated_at=now_utc)


@app.get("/api/reports/download", responses={404: {"description": "Report file not found"}})
def download_report(path: str):
    file_path = Path(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(str(file_path), media_type="application/pdf", filename=file_path.name)


@app.get("/api/education")
def education_materials():
    def dataset_url(relative_path: str) -> str:
        return "/dataset/" + quote(relative_path.replace("\\", "/"), safe="/")

    return {
        "topics": [
            {
                "title": "Disease Identification Basics",
                "description": "How to identify common leaf symptoms and when to act.",
                "media_type": "image-guide",
                "image_url": dataset_url("Tomato leaf curl/leaf curl9_.jpg"),
                "accent": "emerald",
            },
            {
                "title": "Integrated Pest Management",
                "description": "Use preventive agronomy, bio-controls, and targeted chemical usage.",
                "media_type": "short-video",
                "video_url": "https://www.youtube.com/embed/7qQCLMFjRew",
                "youtube_watch_url": "https://youtu.be/7qQCLMFjRew?si=pWTprL0YyDh_vgSx",
                "thumbnail_url": dataset_url("Cashew gumosis/gumosis9_.jpg"),
                "accent": "amber",
            },
            {
                "title": "Soil Health Improvement",
                "description": "Compost use, mulching, and nutrient balancing for resilient crops.",
                "media_type": "infographic",
                "image_url": dataset_url("Maize healthy/healthy9_.jpg"),
                "accent": "teal",
            },
        ]
    }


@app.post("/api/education/live-content", response_model=EducationLiveResponse)
async def education_live_content(payload: EducationLiveRequest):
    topic = payload.topic.strip()
    language = payload.language
    crop_name = payload.crop_name.strip() or "General crop"
    disease_name = payload.disease_name.strip() or "General condition"

    prompt = (
        f"Generate farmer education content for topic: {topic}. "
        f"Crop context: {crop_name}. Disease context: {disease_name}. "
        "Return exactly 1 concise summary paragraph and 5 actionable bullet points in simple language."
    )

    answer = await ai_assistant.chat(
        prompt,
        language,
        {"crop_name": crop_name, "disease_name": disease_name, "region": "education"},
    )

    lines = [line.strip(" -•\t") for line in answer.splitlines() if line.strip()]
    if not lines:
        lines = ["No content generated."]

    summary = lines[0]
    key_points = [line for line in lines[1:] if line][:5]
    if not key_points:
        key_points = [
            "Inspect crop leaves regularly.",
            "Act early when symptoms appear.",
            "Keep field sanitation and tool hygiene.",
            "Use balanced nutrition and proper irrigation timing.",
            "Track progress with periodic images.",
        ]

    return EducationLiveResponse(
        topic=topic,
        language=language,
        summary=summary,
        key_points=key_points,
        generated_at=datetime.now(timezone.utc),
    )
