from pathlib import Path
from typing import Dict, Tuple

import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms


IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def build_transforms(image_size: int = 300) -> Dict[str, transforms.Compose]:
    train_transform = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.RandomRotation(degrees=25),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.3),
        transforms.ColorJitter(brightness=0.3, contrast=0.2, saturation=0.2),
        transforms.RandomResizedCrop(image_size, scale=(0.8, 1.0)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    eval_transform = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    return {"train": train_transform, "val": eval_transform, "test": eval_transform}


def build_dataloaders(
    split_dir: Path,
    image_size: int,
    batch_size: int,
    num_workers: int,
) -> Tuple[Dict[str, DataLoader], Dict[str, datasets.ImageFolder]]:
    transforms_map = build_transforms(image_size=image_size)

    datasets_map = {
        phase: datasets.ImageFolder(root=str(split_dir / phase), transform=transforms_map[phase])
        for phase in ["train", "val", "test"]
    }

    loaders_map = {
        phase: DataLoader(
            datasets_map[phase],
            batch_size=batch_size,
            shuffle=(phase == "train"),
            num_workers=num_workers,
            pin_memory=torch.cuda.is_available(),
        )
        for phase in ["train", "val", "test"]
    }

    return loaders_map, datasets_map
