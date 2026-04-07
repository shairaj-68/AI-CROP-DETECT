from typing import Literal

import torch.nn as nn
from torchvision import models
from torchvision.models import (
    EfficientNet_B3_Weights,
    ResNet50_Weights,
)


Architecture = Literal["efficientnet_b3", "resnet50"]


def create_model(num_classes: int, architecture: Architecture = "efficientnet_b3", pretrained: bool = True):
    if architecture == "efficientnet_b3":
        weights = EfficientNet_B3_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.efficientnet_b3(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(in_features, num_classes)
        return model

    if architecture == "resnet50":
        weights = ResNet50_Weights.IMAGENET1K_V2 if pretrained else None
        model = models.resnet50(weights=weights)
        in_features = model.fc.in_features
        model.fc = nn.Linear(in_features, num_classes)
        return model

    raise ValueError(f"Unsupported architecture: {architecture}")
