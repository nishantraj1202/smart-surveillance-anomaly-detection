import os
from pathlib import Path

import torch
import torch.nn as nn
from pytorchvideo.models.hub.x3d import checkpoint_paths
from pytorchvideo.models.x3d import create_x3d

import config


def _resolve_x3d_checkpoint() -> str | None:
    env_value = os.environ.get("X3D_CHECKPOINT_PATH")
    candidates = [
        env_value,
        str(config.X3D_CHECKPOINT_PATH),
        str(Path(__file__).resolve().parent / "models" / "X3D_M.pyth"),
    ]

    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if path.exists():
            return str(path)

    return None


def _build_x3d_m() -> nn.Module:
    return create_x3d(
        input_clip_length=16,
        input_crop_size=224,
    )


def _load_local_checkpoint(model: nn.Module, checkpoint_path: str) -> None:
    checkpoint = torch.load(checkpoint_path, map_location="cpu")
    state_dict = checkpoint["model_state"] if isinstance(checkpoint, dict) and "model_state" in checkpoint else checkpoint
    model.load_state_dict(state_dict)


class X3DFeatureExtractor(nn.Module):
    """
    Wraps X3D-M so that forward() returns (B, 2048) feature vectors
    instead of class logits.
    """

    def __init__(self, device: str = "cuda"):
        super().__init__()
        self.device = device

        checkpoint_path = _resolve_x3d_checkpoint()
        allow_remote = os.environ.get("ALLOW_X3D_REMOTE_DOWNLOAD", "false").lower() == "true"

        if checkpoint_path:
            print(f"[x3d_model] Loading X3D-M weights from local checkpoint: {checkpoint_path}")
            model = _build_x3d_m()
            _load_local_checkpoint(model, checkpoint_path)
        elif allow_remote:
            from pytorchvideo.models.hub.x3d import x3d_m

            print(f"[x3d_model] Local checkpoint not found. Downloading from {checkpoint_paths['x3d_m']}")
            model = x3d_m(pretrained=True, progress=False)
        else:
            raise FileNotFoundError(
                "X3D-M weights not found. Add a local checkpoint at "
                f"'{config.X3D_CHECKPOINT_PATH}' or set X3D_CHECKPOINT_PATH. "
                "If you want the old download behavior, set ALLOW_X3D_REMOTE_DOWNLOAD=true."
            )

        head = model.blocks[5]
        if hasattr(head, "proj"):
            head.proj = nn.Identity()
        elif hasattr(head, "output_pool"):
            proj_seq = list(head.output_pool.children())
            head.output_pool = nn.Sequential(*proj_seq[:-1]) if len(proj_seq) > 1 else nn.Identity()
        else:
            for name, child in head.named_children():
                if isinstance(child, nn.Linear):
                    setattr(head, name, nn.Identity())
                    break

        if hasattr(head, "activation"):
            head.activation = nn.Identity()

        self.backbone = model.to(device)
        print("[x3d_model] X3D-M ready. Output dim: 2048")

    def forward(self, x):
        feats = self.backbone(x)
        if feats.dim() > 2:
            feats = feats.flatten(1)
        return feats


def load_x3d_pretrained(device: str = "cuda"):
    return X3DFeatureExtractor(device=device)
