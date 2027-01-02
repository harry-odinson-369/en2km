from pathlib import Path
from typing import Optional
import torch
import whisperx
import src.utils.path as pathutils
from src.models.transcribe import Transcribe
from src.utils.video import ffmpeg

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
COMPUTE_TYPE = "float16" if DEVICE == "cuda" else "int8"

asr_model = None
align_model = None
align_metadata = None


def warmup(language: str = "en"):
    global asr_model, align_model, align_metadata
    if asr_model is None:
        asr_model = whisperx.load_model(
            str(pathutils.get_stt_model_dir()),
            device=DEVICE,
            compute_type=COMPUTE_TYPE,
            language=language,
        )
    if align_model is None:
        # Loads phoneme-level wav2vec2 aligner for exact word boundaries
        align_model, align_metadata = whisperx.load_align_model(
            language_code=language,
            device=DEVICE,
        )


def transcribe(
    audiofile: str | Path,
    language: str = "en",
    output_dir: Optional[str | Path] = None,
) -> dict[int, Transcribe]:
    if asr_model is None or align_model is None:
        warmup(language)
    if asr_model is None:
        return {}

    audio_path = pathutils.validate_file_path(audiofile)
    if audio_path is None:
        raise FileNotFoundError(f"File does not exist: {audiofile}")

    audio = whisperx.load_audio(str(audio_path))

    # 1. Transcribe segments
    raw_result = asr_model.transcribe(audio, batch_size=16, language=language)

    # 2. Phoneme-level forced alignment (locks onto actual spoken words, ignores breaths)
    aligned = whisperx.align(
        raw_result["segments"],
        align_model,
        align_metadata,
        audio,
        DEVICE,
        return_char_alignments=False,
    )

    mapped: dict[int, Transcribe] = {}
    output = Path(output_dir or pathutils.get_default_output_dir()).joinpath("ref_wavs")
    output.mkdir(parents=True, exist_ok=True)

    for i, seg in enumerate(aligned["segments"]):
        words = [w for w in seg.get("words", []) if "start" in w and "end" in w]
        if not words:
            continue
        # Tiny 20ms tail cushion prevents clipping soft final consonants like 'r' in 'leader'
        w_start = max(0.0, float(words[0]["start"]) - 0.015)
        w_end = float(words[-1]["end"]) + 0.025

        ref_path = str(output.joinpath(f"ref_{i}.wav"))
        ffmpeg(
            [
                "-y",
                "-ss",
                f"{w_start:.4f}",
                "-to",
                f"{w_end:.4f}",
                "-i",
                str(audio_path),
                "-c",
                "copy",
                ref_path,
            ]
        )
        mapped[i] = Transcribe(
            index=i,
            start_sec=round(w_start, 3),
            end_sec=round(w_end, 3),
            duration_sec=round(w_end - w_start, 3),
            ref_wav_path=ref_path,
            res_wav_path=None,
            text=seg["text"].strip(),
            video_key="",
            control="",
            target="",
        )
    return mapped
