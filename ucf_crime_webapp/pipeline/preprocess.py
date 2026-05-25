"""
Stage 1 for the webapp: preprocess a single video with FFmpeg.
"""

import logging
import os
import shutil
import subprocess
from pathlib import Path

import config

logger = logging.getLogger(__name__)


def resolve_ffmpeg_binary() -> str | None:
    """
    Resolve the FFmpeg executable from PATH, an env override, or common
    Windows install directories.
    """
    candidates: list[str] = []

    env_value = os.environ.get("FFMPEG_BINARY") or str(config.FFMPEG_BINARY)
    if env_value:
        candidates.append(env_value)

    candidates.extend(["ffmpeg", "ffmpeg.exe"])

    local_bin = Path(__file__).resolve().parents[1] / "bin"
    candidates.extend([
        str(local_bin / "ffmpeg.exe"),
        str(local_bin / "ffmpeg"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
    ])

    seen: set[str] = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)

        resolved = shutil.which(candidate)
        if resolved:
            return resolved

        if Path(candidate).exists():
            return candidate

    return None


def preprocess_video(
    input_path: str | Path,
    output_path: str | Path,
    target_fps: int = 30,
    width: int = 224,
    height: int = 224,
    timeout_sec: int = 1800,
) -> tuple[bool, str | None]:
    """
    Preprocess a single video using FFmpeg.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        return False, f"Input file not found: {input_path}"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg_binary = resolve_ffmpeg_binary()
    if not ffmpeg_binary:
        return False, (
            "FFmpeg not found. Add ffmpeg to PATH or set FFMPEG_BINARY "
            "to the full ffmpeg.exe path."
        )

    cmd = [
        ffmpeg_binary,
        "-i",
        str(input_path),
        "-vf",
        f"fps={target_fps},scale={width}:{height}",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "23",
        "-an",
        "-y",
        str(output_path),
    ]

    logger.info(f"FFmpeg: {input_path.name} -> {output_path.name}")
    logger.debug(f"CMD: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
            check=False,
        )

        if result.returncode == 0:
            size_mb = output_path.stat().st_size / (1024 ** 2)
            logger.info(f"  OK Preprocessed: {size_mb:.1f} MB")
            return True, None

        err = result.stderr.decode("utf-8", errors="ignore")
        short_err = err[:300].strip()
        logger.error(f"  FAIL FFmpeg failed (rc={result.returncode}): {short_err}")
        return False, f"FFmpeg error (rc={result.returncode}): {short_err}"

    except subprocess.TimeoutExpired:
        msg = f"FFmpeg timed out after {timeout_sec}s"
        logger.error(f"  FAIL {msg}")
        return False, msg

    except FileNotFoundError:
        msg = (
            "FFmpeg executable could not be launched. Check PATH or set "
            "FFMPEG_BINARY to the full ffmpeg.exe path."
        )
        logger.error(f"  FAIL {msg}")
        return False, msg

    except Exception as e:
        logger.error(f"  FAIL Unexpected error: {e}")
        return False, str(e)
