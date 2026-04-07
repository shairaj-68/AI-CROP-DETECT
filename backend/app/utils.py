import re
from pathlib import Path
from typing import Tuple


def is_valid_image_file(path: Path) -> bool:
    return path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_class_label(class_name: str) -> Tuple[str, str]:
    normalized = re.sub(r"\s+", "_", class_name.strip())
    parts = normalized.split("_", 1)

    if len(parts) == 1:
        crop = parts[0].replace("_", " ").title()
        return crop, "Unknown"

    crop = parts[0].replace("_", " ").title()
    disease = parts[1].replace("_", " ").title()
    return crop, disease
