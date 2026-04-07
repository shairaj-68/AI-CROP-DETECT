import io
import json
from pathlib import Path
from typing import Dict, Any

from app.config import MODEL_DIR, UNCERTAINTY_THRESHOLD
from app.utils import parse_class_label


class InferenceService:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.model_dir = model_dir
        self.model = None
        self.meta = None
        self.device = "cpu"
        self.ready = False
        self.load_error = ""

    def load(self) -> None:
        try:
            from ultralytics import YOLO
        except Exception as exc:
            self.ready = False
            self.load_error = f"Ultralytics unavailable: {exc}"
            raise RuntimeError(self.load_error) from exc

        meta_path = self.model_dir / "model_meta.json"

        if not meta_path.exists():
            raise FileNotFoundError(f"Model metadata not found: {meta_path}")

        with open(meta_path, "r", encoding="utf-8") as f:
            self.meta = json.load(f)

        # Load YOLOv8 model
        model_path = self.meta.get("model_path")
        if not model_path:
            # Fallback to default location
            model_path = "E:/PROJECTSCSE/CROPDETECTION/runs/classify/workspace/models/yolov8_crop_disease/weights/best.pt"
        
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Model weights not found: {model_path}")

        self.model = YOLO(model_path)
        self.ready = True
        self.load_error = ""

    def predict(self, image_bytes: bytes) -> Dict[str, Any]:
        from PIL import Image

        if self.model is None or self.meta is None:
            raise RuntimeError("Inference model not loaded")

        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        
        # Run YOLOv8 classification
        results = self.model.predict(image, verbose=False)
        result = results[0]
        
        # Get prediction
        probs = result.probs
        pred_idx = int(probs.top1)
        conf_value = float(probs.top1conf)
        
        # Map index to class name
        idx_to_class = {int(k): v for k, v in self.meta["idx_to_class"].items()}
        
        # YOLOv8 may have its own class names - try model's names first
        if hasattr(result, 'names') and result.names:
            raw_class = result.names[pred_idx]
        else:
            raw_class = idx_to_class.get(pred_idx, f"Unknown class {pred_idx}")
        
        crop_name, disease_name = parse_class_label(raw_class)
        uncertain = conf_value < UNCERTAINTY_THRESHOLD

        message = "Prediction successful."
        if uncertain:
            message = "Low confidence prediction. Please upload a clearer leaf image."

        return {
            "crop_name": crop_name,
            "disease_name": disease_name,
            "confidence": conf_value,
            "uncertain": uncertain,
            "message": message,
        }
