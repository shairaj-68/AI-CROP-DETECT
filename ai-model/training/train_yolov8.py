"""
YOLOv8 Classification Training Script for Crop Disease Detection
"""
import argparse
from pathlib import Path
from ultralytics import YOLO


def parse_args():
    parser = argparse.ArgumentParser(description="Train YOLOv8 classifier for crop disease detection")
    parser.add_argument("--data", type=str, default="workspace/splits", help="Path to dataset splits folder")
    parser.add_argument(
        "--model",
        type=str,
        default="ai-model/models/yolov8n-cls.pt",
        help="YOLOv8 classification model variant or path",
    )
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=224, help="Image size for training")
    parser.add_argument("--batch", type=int, default=32, help="Batch size")
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--device", type=str, default="0", help="Device to use (0 for GPU, cpu for CPU)")
    parser.add_argument("--workers", type=int, default=4, help="Number of data loader workers")
    parser.add_argument("--project", type=str, default="workspace/models", help="Project directory")
    parser.add_argument("--name", type=str, default="yolov8_crop_disease", help="Experiment name")
    return parser.parse_args()


def main():
    args = parse_args()
    
    # Initialize YOLOv8 classification model
    print(f"\n{'='*60}")
    print(f"YOLOv8 Crop Disease Classification Training")
    print(f"{'='*60}")
    print(f"Model: {args.model}")
    print(f"Dataset: {args.data}")
    print(f"Epochs: {args.epochs}")
    print(f"Image Size: {args.imgsz}")
    print(f"Batch Size: {args.batch}")
    print(f"Device: {args.device}")
    print(f"{'='*60}\n")
    
    # Load pretrained YOLOv8 classification model
    model = YOLO(args.model)
    
    # Train the model
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        patience=args.patience,
        device=args.device,
        workers=args.workers,
        project=args.project,
        name=args.name,
        exist_ok=True,
        pretrained=True,
        optimizer="AdamW",
        lr0=0.001,
        lrf=0.01,
        momentum=0.9,
        weight_decay=0.0005,
        warmup_epochs=3,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,
        close_mosaic=10,
        amp=True,  # Automatic mixed precision
        verbose=True,
    )
    
    print(f"\n{'='*60}")
    print("Training Complete!")
    print(f"{'='*60}")
    
    # Validate on test set
    print("\nEvaluating on test set...")
    best_model_path = Path(args.project) / args.name / "weights" / "best.pt"
    
    if best_model_path.exists():
        best_model = YOLO(str(best_model_path))
        test_results = best_model.val(
            data=args.data,
            split="test",
            imgsz=args.imgsz,
            batch=args.batch,
            device=args.device,
        )
        
        print(f"\n{'='*60}")
        print("TEST SET RESULTS")
        print(f"{'='*60}")
        print(f"Top-1 Accuracy: {test_results.top1:.4f} ({test_results.top1 * 100:.2f}%)")
        print(f"Top-5 Accuracy: {test_results.top5:.4f} ({test_results.top5 * 100:.2f}%)")
        print(f"{'='*60}")
        print(f"\nBest model saved at: {best_model_path}")
    else:
        print(f"Warning: Best model not found at {best_model_path}")
    
    return results


if __name__ == "__main__":
    main()
