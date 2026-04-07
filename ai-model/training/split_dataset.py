import random
import shutil
from pathlib import Path
from typing import Dict, List

from app.config import DATASET_DIR, SPLIT_DIR
from app.utils import is_valid_image_file


SEED = 42
TRAIN_RATIO = 0.8
VAL_RATIO = 0.1
TEST_RATIO = 0.1


def discover_class_directories(dataset_root: Path) -> List[Path]:
    class_dirs = []
    for path in dataset_root.iterdir():
        if not path.is_dir():
            continue
        if path.name in {"app", "training", "workspace", ".dist", ".git", "__pycache__"}:
            continue
        has_images = any(is_valid_image_file(f) for f in path.rglob("*") if f.is_file())
        if has_images:
            class_dirs.append(path)
    return sorted(class_dirs)


def collect_images(class_dir: Path) -> List[Path]:
    return [p for p in class_dir.rglob("*") if p.is_file() and is_valid_image_file(p)]


def split_items(items: List[Path]) -> Dict[str, List[Path]]:
    random.shuffle(items)
    n_total = len(items)
    n_train = int(n_total * TRAIN_RATIO)
    n_val = int(n_total * VAL_RATIO)
    n_test = n_total - n_train - n_val

    train_items = items[:n_train]
    val_items = items[n_train:n_train + n_val]
    test_items = items[n_train + n_val:n_train + n_val + n_test]

    return {"train": train_items, "val": val_items, "test": test_items}


def prepare_split_dirs(reset: bool = True) -> None:
    if reset and SPLIT_DIR.exists():
        shutil.rmtree(SPLIT_DIR)
    for split in ["train", "val", "test"]:
        (SPLIT_DIR / split).mkdir(parents=True, exist_ok=True)


def copy_split(class_name: str, split_map: Dict[str, List[Path]]) -> None:
    for split_name, files in split_map.items():
        target_dir = SPLIT_DIR / split_name / class_name
        target_dir.mkdir(parents=True, exist_ok=True)
        for src in files:
            dst = target_dir / src.name
            if dst.exists():
                stem = src.stem
                suffix = src.suffix
                counter = 1
                while dst.exists():
                    dst = target_dir / f"{stem}_{counter}{suffix}"
                    counter += 1
            shutil.copy2(src, dst)


def run_split(dataset_root: Path = DATASET_DIR, seed: int = SEED) -> None:
    random.seed(seed)
    prepare_split_dirs(reset=True)
    class_dirs = discover_class_directories(dataset_root)

    if not class_dirs:
        raise RuntimeError(f"No class directories with images found in {dataset_root}")

    for class_dir in class_dirs:
        class_name = class_dir.name
        images = collect_images(class_dir)
        if len(images) < 10:
            print(f"Skipping class '{class_name}' (only {len(images)} images)")
            continue
        split_map = split_items(images)
        copy_split(class_name, split_map)
        print(
            f"{class_name}: train={len(split_map['train'])}, val={len(split_map['val'])}, test={len(split_map['test'])}"
        )


if __name__ == "__main__":
    run_split()
    print(f"Dataset split completed at: {SPLIT_DIR}")
