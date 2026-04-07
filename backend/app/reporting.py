from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def build_damage_report(output_path: Path, prediction: dict) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(output_path), pagesize=A4)
    width, height = A4

    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "AI Crop Damage Assessment Report")

    y -= 30
    c.setFont("Helvetica", 11)
    lines = [
        f"Generated at: {datetime.utcnow().isoformat()}Z",
        f"Image name: {prediction['image_name']}",
        f"Crop: {prediction['crop_name']}",
        f"Disease: {prediction['disease_name']}",
        f"Confidence: {prediction['confidence']:.2%}",
        f"Health score: {prediction['health_score']}/100",
        f"Region: {prediction['region']}",
        f"Prediction timestamp: {prediction['created_at']}",
    ]

    for line in lines:
        c.drawString(50, y, line)
        y -= 20

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Analysis Summary")
    y -= 20

    c.setFont("Helvetica", 10)
    summary = (
        "This report is generated from AI-assisted visual diagnosis and should be used as supporting "
        "evidence for field verification or crop insurance processing."
    )
    c.drawString(50, y, summary[:95])
    y -= 16
    c.drawString(50, y, summary[95:])

    c.showPage()
    c.save()
