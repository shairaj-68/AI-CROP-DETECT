import argparse
import json
from pathlib import Path

from app.inference import InferenceService


def main() -> None:
    parser = argparse.ArgumentParser(description="Run crop disease prediction on a single image")
    parser.add_argument("image", type=Path, nargs="?", help="Path to input image file")
    args = parser.parse_args()

    if args.image is None:
        print("Usage: python predict.py <image_path>")
        return

    if not args.image.exists() or not args.image.is_file():
        raise SystemExit(f"Image not found: {args.image}")

    service = InferenceService()
    service.load()

    image_bytes = args.image.read_bytes()
    result = service.predict(image_bytes)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
