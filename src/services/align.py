from pathlib import Path
import librosa
import soundfile as sf
from src.models.transcribe import Transcribe
from src.models.region import RegionSegment
import uuid
from faster_whisper.vad import get_speech_timestamps, VadOptions

def auto_create_regions(
    t: Transcribe,
    pad_sec: float = 0.04,
    max_speed: float = 1.45,
) -> list[RegionSegment]:
    """
    Uses Silero VAD (via faster-whisper) to detect ONLY human speech boundaries
    in `t.res_wav_path` and sets speed to fit `t.duration_sec` if needed.
    """
    if not t.res_wav_path or not Path(t.res_wav_path).is_file():
        return []

    target_dur = float(t.end_sec) - float(t.start_sec)
    if target_dur <= 0.05:
        return []

    # 1. Load audio and resample to 16 kHz mono (required by Silero VAD)
    audio, sr = sf.read(str(t.res_wav_path), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    total_dur = len(audio) / sr

    audio_16k = librosa.resample(audio, orig_sr=sr, target_sr=16000) if sr != 16000 else audio

    # 2. Detect human speech intervals (ignores non-speech noise & dead air)
    speech_chunks = get_speech_timestamps(
        audio_16k,
        vad_options=VadOptions(
            threshold=0.35,               # Sensitive enough for soft Khmer consonants
            min_speech_duration_ms=80,    # Ignores tiny clicks < 80ms
            min_silence_duration_ms=350,  # Keeps natural mid-word pauses intact
            speech_pad_ms=40,             # 40ms safety buffer around words
        ),
    )

    if not speech_chunks:
        t.speed = 1.0
        t.regions = []
        return []

    # 3. Take the outer speech envelope (first spoken word start -> last spoken word end)
    trim_start = max(0.0, (speech_chunks[0]["start"] / 16000.0) - pad_sec)
    trim_end = min(total_dur, (speech_chunks[-1]["end"] / 16000.0) + pad_sec)
    speech_dur = max(0.05, trim_end - trim_start)

    # 4. Calculate speed only if spoken audio exceeds target_dur
    if speech_dur > target_dur:
        speed = round(min(max_speed, speech_dur / target_dur), 2)
    else:
        speed = 1.0

    region = RegionSegment(
        id=f"region-{uuid.uuid4().hex[:10]}",
        start=round(trim_start, 4),
        end=round(trim_end, 4),
        speed=speed,
    )

    t.speed = 1.0
    t.regions = [region]
    return t.regions


# def auto_create_regions(
#     t: Transcribe,
#     top_db: float = 18.0,
#     pad_sec: float = 0.03,
#     min_speed: float = 0.90,
#     max_speed: float = 1.40,
# ) -> list[RegionSegment]:
#     """
#     Detects non-silent speech intervals in `t.res_wav_path`, computes the speed
#     needed to match `t.ref_wav_path`'s spoken duration, and assigns `t.regions`.
#     Leaves `t.start_sec` and `t.end_sec` completely unchanged.
#     """
#     if not t.res_wav_path or not Path(t.res_wav_path).is_file():
#         return []
#     if not t.ref_wav_path or not Path(t.ref_wav_path).is_file():
#         return []

#     # 1. Measure active spoken duration of the original ref_wav (excluding silence)
#     ref_y, ref_sr = sf.read(str(t.ref_wav_path), dtype="float32")
#     if ref_y.ndim > 1:
#         ref_y = ref_y.mean(axis=1)
#     ref_trimmed, _ = librosa.effects.trim(ref_y, top_db=top_db)
#     target_speech_dur = len(ref_trimmed) / ref_sr

#     # 2. Find all non-silent speech intervals in the generated Khmer res_wav
#     res_y, res_sr = sf.read(str(t.res_wav_path), dtype="float32")
#     if res_y.ndim > 1:
#         res_y = res_y.mean(axis=1)
#     total_res_dur = len(res_y) / res_sr

#     intervals = librosa.effects.split(
#         res_y, top_db=top_db, frame_length=1024, hop_length=256
#     )
#     if len(intervals) == 0:
#         return []

#     # 3. Convert sample intervals to padded seconds and merge intervals that overlap
#     pad_samples = int(pad_sec * res_sr)
#     raw_bounds: list[list[float]] = []
#     for s_idx, e_idx in intervals:
#         s_sec = max(0.0, (int(s_idx) - pad_samples) / res_sr)
#         e_sec = min(total_res_dur, (int(e_idx) + pad_samples) / res_sr)
#         if raw_bounds and s_sec <= raw_bounds[-1][1]:
#             raw_bounds[-1][1] = max(raw_bounds[-1][1], e_sec)
#         else:
#             raw_bounds.append([s_sec, e_sec])

#     # 4. Calculate total Khmer speech duration across all detected regions
#     total_tts_speech_dur = sum(e - s for s, e in raw_bounds)

#     # 5. Compute speed so summed region duration matches target_speech_dur
#     if target_speech_dur > 0.1 and total_tts_speech_dur > 0.1:
#         speed = total_tts_speech_dur / target_speech_dur
#         speed = round(max(min_speed, min(max_speed, speed)), 2)
#     else:
#         speed = 1.0

#     # 6. Build RegionSegment list and attach to `t`
#     regions = [
#         RegionSegment(
#             id=f"region-{uuid.uuid4().hex[:10]}",
#             start=round(s, 4),
#             end=round(e, 4),
#             speed=speed,
#         )
#         for s, e in raw_bounds
#         if (e - s) > 0.04
#     ]

#     t.speed = 1.0
#     t.regions = regions
#     return regions
