"""
Central configuration for the UCF-Crime inference webapp.
Edit paths and device settings here; nothing else needs to change.
"""

import os
from pathlib import Path

# Project root
BASE_DIR = Path("")

# Model checkpoint
CHECKPOINT_PATH = BASE_DIR / "outputs" / "stage3" / "checkpoints" / "best_model.pt"
X3D_CHECKPOINT_PATH = Path(
    os.environ.get(
        "X3D_CHECKPOINT_PATH",
        str(BASE_DIR / "models" / "X3D_M.pyth"),
    )
)

# Device configuration
# Set USE_GPU = True if a CUDA-capable GPU is available on this machine.
# The app will fall back to CPU automatically if CUDA is not found even when True.
USE_GPU = os.environ.get("USE_GPU", "true").lower() == "true"

# X3D-M feature extraction
# Keep chunk_size low on CPU to avoid RAM exhaustion.
# On GPU you can increase this value substantially.
CHUNK_SIZE_CPU = 5000
CHUNK_SIZE_GPU = 30000

BATCH_SIZE_CPU = 4
BATCH_SIZE_GPU = 32

# Preprocessing
FFMPEG_BINARY = r"C:/ffmpeg/bin/ffmpeg.exe"
TARGET_FPS = 30
TARGET_WIDTH = 224
TARGET_HEIGHT = 224
FFMPEG_BINARY = os.environ.get("FFMPEG_BINARY", "ffmpeg")

# Inference
SCORE_THRESHOLD = 0.5
SMOOTH_WINDOW = 7

# Webapp temp storage
WEBAPP_DIR = Path(__file__).parent
TEMP_DIR = WEBAPP_DIR / "temp"
UPLOAD_DIR = TEMP_DIR / "uploads"
PREPROCESSED_DIR = TEMP_DIR / "preprocessed"
FEATURES_DIR = TEMP_DIR / "features"
RESULTS_DIR = TEMP_DIR / "results"

# Max upload size (bytes) - 2 GB
MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024

# Segment parameters (must match Stage 2 exactly)
WINDOW_FRAMES = 16
STRIDE_FRAMES = 8
FPS = 30
