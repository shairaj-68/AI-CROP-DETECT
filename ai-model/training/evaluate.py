import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from tqdm import tqdm

from app.config import METRICS_DIR, MODEL_DIR, SPLIT_DIR
from training.dataset import build_dataloaders
from training.model import create_model


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate trained crop disease model")
    parser.add_argument("--split_dir", type=Path, default=SPLIT_DIR)
    parser.add_argument("--model_path", type=Path, default=MODEL_DIR / "best_model.pth")
    parser.add_argument("--meta_path", type=Path, default=MODEL_DIR / "model_meta.json")
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--num_workers", type=int, default=4)
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    architecture = meta["architecture"]
    image_size = int(meta["image_size"])
    idx_to_class = {int(k): v for k, v in meta["idx_to_class"].items()}

    dataloaders, _ = build_dataloaders(
        split_dir=args.split_dir,
        image_size=image_size,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = create_model(num_classes=len(idx_to_class), architecture=architecture, pretrained=False)
    model.load_state_dict(torch.load(args.model_path, map_location=device))
    model = model.to(device)
    model.eval()

    all_preds = []
    all_labels = []

    with torch.no_grad():
        for images, labels in tqdm(dataloaders["test"], desc="Evaluating", leave=False):
            images = images.to(device)
            outputs = model(images)
            preds = outputs.argmax(dim=1).cpu().tolist()
            all_preds.extend(preds)
            all_labels.extend(labels.tolist())

    accuracy = accuracy_score(all_labels, all_preds)
    precision, recall, f1, _ = precision_recall_fscore_support(all_labels, all_preds, average="weighted", zero_division=0)

    target_names = [idx_to_class[i] for i in range(len(idx_to_class))]
    report = classification_report(all_labels, all_preds, target_names=target_names, zero_division=0, output_dict=True)
    cm = confusion_matrix(all_labels, all_preds)

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    metrics_path = METRICS_DIR / "evaluation_metrics.json"
    report_path = METRICS_DIR / "classification_report.json"
    cm_image_path = METRICS_DIR / "confusion_matrix.png"

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "accuracy": accuracy,
                "precision_weighted": precision,
                "recall_weighted": recall,
                "f1_weighted": f1,
            },
            f,
            indent=2,
        )

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    plt.figure(figsize=(14, 12))
    sns.heatmap(cm, cmap="Blues", linewidths=0.3)
    plt.title("Confusion Matrix")
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.tight_layout()
    plt.savefig(cm_image_path, dpi=180)
    plt.close()

    print(f"Accuracy: {accuracy:.4f}")
    print(f"Precision (weighted): {precision:.4f}")
    print(f"Recall (weighted): {recall:.4f}")
    print(f"F1-score (weighted): {f1:.4f}")
    print(f"Metrics saved to: {metrics_path}")
    print(f"Confusion matrix saved to: {cm_image_path}")


if __name__ == "__main__":
    main()
