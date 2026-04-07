import argparse
import json
from copy import deepcopy
from pathlib import Path

import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from tqdm import tqdm

from app.config import DEFAULT_ARCH, DEFAULT_IMAGE_SIZE, MODEL_DIR, SPLIT_DIR
from training.dataset import build_dataloaders
from training.model import create_model


def parse_args():
    parser = argparse.ArgumentParser(description="Train crop disease classifier")
    parser.add_argument("--split_dir", type=Path, default=SPLIT_DIR)
    parser.add_argument("--architecture", type=str, default=DEFAULT_ARCH, choices=["efficientnet_b3", "resnet50"])
    parser.add_argument("--image_size", type=int, default=DEFAULT_IMAGE_SIZE)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--learning_rate", type=float, default=1e-4)
    parser.add_argument("--weight_decay", type=float, default=1e-4)
    parser.add_argument("--patience", type=int, default=7)
    parser.add_argument("--num_workers", type=int, default=4)
    return parser.parse_args()


def run_epoch(model, loader, criterion, optimizer, device, train_mode: bool):
    model.train() if train_mode else model.eval()
    running_loss = 0.0
    running_correct = 0
    total = 0

    with torch.set_grad_enabled(train_mode):
        for images, labels in tqdm(loader, leave=False):
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)

            if train_mode:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

            preds = outputs.argmax(dim=1)
            running_loss += loss.item() * images.size(0)
            running_correct += (preds == labels).sum().item()
            total += labels.size(0)

    epoch_loss = running_loss / max(total, 1)
    epoch_acc = running_correct / max(total, 1)
    return epoch_loss, epoch_acc


def main():
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    dataloaders, datasets_map = build_dataloaders(
        split_dir=args.split_dir,
        image_size=args.image_size,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
    )

    num_classes = len(datasets_map["train"].classes)
    class_to_idx = datasets_map["train"].class_to_idx

    model = create_model(num_classes=num_classes, architecture=args.architecture, pretrained=True).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = AdamW(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    scheduler = ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=3, verbose=True)

    best_val_acc = 0.0
    best_state = deepcopy(model.state_dict())
    no_improve_count = 0

    history = []

    for epoch in range(args.epochs):
        train_loss, train_acc = run_epoch(model, dataloaders["train"], criterion, optimizer, device, train_mode=True)
        val_loss, val_acc = run_epoch(model, dataloaders["val"], criterion, optimizer, device, train_mode=False)

        scheduler.step(val_acc)

        current_lr = optimizer.param_groups[0]["lr"]
        history.append(
            {
                "epoch": epoch + 1,
                "train_loss": train_loss,
                "train_acc": train_acc,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "lr": current_lr,
            }
        )

        print(
            f"Epoch {epoch+1}/{args.epochs} | "
            f"train_loss={train_loss:.4f}, train_acc={train_acc:.4f}, "
            f"val_loss={val_loss:.4f}, val_acc={val_acc:.4f}, lr={current_lr:.6f}"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state = deepcopy(model.state_dict())
            no_improve_count = 0
        else:
            no_improve_count += 1

        if no_improve_count >= args.patience:
            print(f"Early stopping triggered at epoch {epoch+1}")
            break

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    best_model_path = MODEL_DIR / "best_model.pth"
    meta_path = MODEL_DIR / "model_meta.json"
    history_path = MODEL_DIR / "train_history.json"

    torch.save(best_state, best_model_path)

    metadata = {
        "architecture": args.architecture,
        "image_size": args.image_size,
        "num_classes": num_classes,
        "class_to_idx": class_to_idx,
        "idx_to_class": {str(v): k for k, v in class_to_idx.items()},
        "best_val_accuracy": best_val_acc,
    }

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    print(f"Best model saved at: {best_model_path}")
    print(f"Metadata saved at: {meta_path}")


if __name__ == "__main__":
    main()
