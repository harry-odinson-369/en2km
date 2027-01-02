from pathlib import Path

from typing import Optional
import wave
import numpy as np
from faster_whisper import WhisperModel
from pydub import AudioSegment
import src.utils.path as pathutils
from src.models.transcribe import Transcribe

whisper: Optional[WhisperModel] = None


def warmup():
    global whisper

    if whisper is not None:
        return whisper

    whisper = WhisperModel(
        str(pathutils.get_stt_model_dir()), device="cuda", compute_type="float16"
    )

    return whisper


def load_audio(audiofile: str | Path):
    audio_path = pathutils.validate_file_path(audiofile)
    if audio_path is None:
        raise FileNotFoundError(f"File does not exist: {audiofile}")
    with wave.open(str(audio_path), "rb") as wf:
        sr = wf.getframerate()
        channels = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        audio_np = audio_np.reshape(-1, channels).mean(axis=1)
    if sr != 16000:
        vocals_16k = (
            AudioSegment.from_wav(str(audio_path)).set_frame_rate(16000).set_channels(1)
        )
        audio_np = (
            np.array(vocals_16k.get_array_of_samples(), dtype=np.float32) / 32768.0
        )
    return audio_np


def transcribe(
    audiofile: str | Path,
    language: str = "en",
    vad_filter: bool = True,
    vad_parameters: dict = dict(min_silence_duration_ms=400),
    output_dir: Optional[str | Path] = None,
):
    if whisper is None:
        raise RuntimeError("warmup must be called before transcribe!")
    audio_path = pathutils.validate_file_path(audiofile)
    audio_np = load_audio(audiofile)
    results, _ = whisper.transcribe(
        audio_np,
        language=language,
        vad_filter=vad_filter,
        vad_parameters=vad_parameters,
        word_timestamps=True,
    )

    segments = list(results)
    mapped: dict[int, Transcribe] = {}
    vocals_audio = AudioSegment.from_wav(audio_path)

    output = Path(output_dir or pathutils.get_default_output_dir()).joinpath("ref_wavs")
    output.mkdir(parents=True, exist_ok=True)

    for i, seg in enumerate(segments):
        w_start = seg.words[0].start if seg.words else seg.start
        w_end = seg.words[-1].end if seg.words else seg.end
        start_ms = w_start * 1000
        end_ms = w_end * 1000
        ref_path = str(output.joinpath(f"ref_{i}.wav"))
        vocals_audio[start_ms:end_ms].export(ref_path, format="wav")

        mapped[i] = Transcribe(
            index=i,
            start_sec=w_start,
            end_sec=w_end,
            duration_sec=round(w_end - w_start, 2),
            ref_wav_path=ref_path,
            res_wav_path=None,
            text=seg.text.strip(),
            video_key="",
            control="",
            target="",
        )

    return mapped
