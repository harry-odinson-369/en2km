from pathlib import Path
import uuid
import numpy as np
import soundfile as sf
from src.models.transcribe import Transcribe, RegionSegment


def auto_align_transcribe(
    t: Transcribe,
    silence_db: float = -42.0,
    pad_sec: float = 0.03,
    max_speed: float = 1.45,
) -> None:
    return