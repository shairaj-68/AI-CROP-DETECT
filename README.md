# AI Smart Agriculture Platform

Modern AI-powered agriculture platform for crop disease detection, farmer advisory, and smart farming support.

## Features

- React + Tailwind CSS responsive web frontend for farmers and insurance users
- FastAPI backend with modular `/api/*` endpoints
- AI disease detection from crop image with confidence and health score
- AI Crop Doctor advisory: disease causes, treatment, prevention, and action plan
- Multilingual AI assistant (English, Hindi, Tamil) with voice input/output support in browser
- Early outbreak alert analytics by region
- Insurance report generation as PDF
- Community knowledge posts and growth tracking timeline
- Weather-based disease risk estimation
- Existing training pipeline with transfer learning, augmentation, metrics, and best-model save

## Project Structure

```text
app/
  api.py
  ai_assistant.py
  main.py
  inference.py
  database.py
  reporting.py
  schemas.py
  config.py
  utils.py
frontend/
  src/
    App.jsx
    api.js
    styles.css
    components/
      HealthGauge.jsx
  package.json
  vite.config.js
training/
  split_dataset.py
  dataset.py
  model.py
  train.py
  evaluate.py
  export.py
workspace/
  splits/
  models/
  metrics/
  prediction_history.db
  reports/
```

## Setup

Python requirement: `3.10` to `3.12` (PyTorch in this project is not compatible with Python `3.14`).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Frontend setup:

```bash
cd frontend
npm install
```

## Environment Variables

Set these in your shell before running backend:

```bash
set OPENROUTER_API_KEY=your_key_here
set OPENROUTER_MODEL=openai/gpt-4o-mini
set FRONTEND_ORIGIN=http://localhost:5173
```

If `OPENROUTER_API_KEY` is missing, the platform uses safe fallback advisory/chat responses.

## 1) Create Train/Val/Test Splits

```bash
python -m training.split_dataset
```

Splits are generated in `workspace/splits` with class-preserving folder names.

## 2) Train Model

```bash
python -m training.train --architecture efficientnet_b3 --epochs 30 --batch_size 32
```

Optional architecture:

```bash
python -m training.train --architecture resnet50
```

Artifacts written to `workspace/models`:

- `best_model.pth`
- `model_meta.json`
- `train_history.json`

## 3) Evaluate Model

```bash
python -m training.evaluate
```

Evaluation outputs in `workspace/metrics`:

- `evaluation_metrics.json`
- `classification_report.json`
- `confusion_matrix.png`

## 4) Export Optimized Model

TorchScript:

```bash
python -m training.export
```

TorchScript + ONNX:

```bash
python -m training.export --export_onnx
```

## 5) Run Web App

```bash
python -m app.main
```

Run frontend in another terminal:

```bash
cd frontend
npm run dev
```

Open:

- `http://localhost:5173/` for React web app
- `http://localhost:8000/docs` for backend API docs

## API Contract

### POST `/api/predict`

Request: multipart form-data with file field `file`

Response:

```json
{
  "prediction_id": 101,
  "crop_name": "Tomato",
  "disease_name": "Leaf Blight",
  "confidence": 0.9421,
  "health_score": 69,
  "status_label": "Mild Infection",
  "uncertain": false,
  "message": "Prediction successful."
}
```

If `confidence < 0.70`, `uncertain` is `true` and message asks for a clearer image.

### Additional Endpoints

- `GET /api/history`
- `POST /api/advisory`
- `POST /api/chat`
- `POST /api/weather-risk`
- `GET /api/alerts`
- `POST /api/community`, `GET /api/community`
- `POST /api/growth`, `GET /api/growth`
- `POST /api/reports/{prediction_id}`
- `GET /api/reports/download?path=...`
- `GET /api/education`

## Notes

- Keep dataset folders at workspace root (current setup is supported).
- Folder labels with spaces are automatically normalized for crop/disease extraction.
- For production deployment, run with a process manager (Gunicorn/Uvicorn workers), TLS termination, and request size limits.
- Voice assistant uses browser Web Speech APIs; availability depends on browser/device support.
