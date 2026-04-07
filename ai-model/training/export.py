import argparse
import json
from pathlib import Path

import torch

from app.config import MODEL_DIR
from training.model import create_model


def parse_args():
    parser = argparse.ArgumentParser(description="Export model to TorchScript and optionally ONNX")
    parser.add_argument("--model_path", type=Path, default=MODEL_DIR / "best_model.pth")
    parser.add_argument("--meta_path", type=Path, default=MODEL_DIR / "model_meta.json")
    parser.add_argument("--export_onnx", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    architecture = meta["architecture"]
    image_size = int(meta["image_size"])
    num_classes = int(meta["num_classes"])

    model = create_model(num_classes=num_classes, architecture=architecture, pretrained=False)
    state_dict = torch.load(args.model_path, map_location="cpu")
    model.load_state_dict(state_dict)
    model.eval()

    example_input = torch.randn(1, 3, image_size, image_size)
    scripted = torch.jit.trace(model, example_input)
    ts_path = MODEL_DIR / "best_model.ts"
    scripted.save(str(ts_path))
    print(f"TorchScript exported to: {ts_path}")

    if args.export_onnx:
        onnx_path = MODEL_DIR / "best_model.onnx"
        torch.onnx.export(
            model,
            example_input,
            str(onnx_path),
            input_names=["input"],
            output_names=["output"],
            dynamic_axes={"input": {0: "batch"}, "output": {0: "batch"}},
            opset_version=12,
        )
        print(f"ONNX exported to: {onnx_path}")


if __name__ == "__main__":
    main()
