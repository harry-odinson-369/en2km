from pathlib import Path
import uuid
import librosa
import numpy as np
import soundfile as sf
from faster_whisper.vad import VadOptions, get_speech_timestamps
from src.models.region import Region
from src.models.transcribe import Transcribe


def _refine_bounds_with_rms(
    audio: np.ndarray,
    sr: int,
    vad_start: float | None,
    vad_end: float | None,
    hop_ms: float = 5.0,
) -> tuple[float, float] | None:
    """
    Expands leading edge backward to catch soft consonants/whispers missed by VAD,
    and trims trailing edge backward to strip dead air / flat tail silence.
    """
    hop = max(1, int(sr * (hop_ms / 1000.0)))
    win = hop * 4  # 20ms sliding RMS window

    if len(audio) < win:
        return None

    # Compute 5ms frame-by-frame RMS energy
    padded = np.pad(audio, (win // 2, win // 2), mode="constant")
    frames = librosa.util.frame(padded, frame_length=win, hop_length=hop)
    rms = np.sqrt(np.mean(frames**2, axis=0))

    peak_rms = float(np.max(rms))
    if peak_rms < 1e-5:
        return None

    # Estimate background noise floor from the quietest 15% of frames
    noise_floor = float(np.percentile(rms, 15))

    # Dynamic thresholds: sensitive enough for soft leading consonants, strict enough to cut trailing air
    lead_thresh = max(noise_floor * 2.5, peak_rms * 0.035)   # ~ -29 dB below peak
    tail_thresh = max(noise_floor * 3.5, peak_rms * 0.055)   # ~ -25 dB below peak

    num_frames = len(rms)

    # 1. Determine anchor search range
    if vad_start is not None and vad_end is not None:
        start_f = min(num_frames - 1, max(0, int((vad_start * sr) / hop)))
        end_f = min(num_frames - 1, max(0, int((vad_end * sr) / hop)))
    else:
        # Fallback for short whispers where VAD returned nothing: find peak frame
        peak_f = int(np.argmax(rms))
        start_f = peak_f
        end_f = peak_f

    # 2. Expand leading boundary BACKWARD from VAD start while speech energy is still present
    # Allow up to 4 consecutive low-energy frames (20ms) for stop-consonant closures (like 'ម៉' / 'ក' / 'ត')
    silent_run = 0
    while start_f > 0:
        if rms[start_f - 1] >= lead_thresh:
            start_f -= 1
            silent_run = 0
        elif silent_run < 4:
            start_f -= 1
            silent_run += 1
        else:
            start_f += silent_run  # Step back to the last active frame
            break

    # 3. Trim trailing silence BACKWARD from VAD end (or file end) until solid vocal energy is hit
    # Also check slightly past vad_end (up to 150ms) in case VAD cut off early, then trim back strictly
    search_end_f = min(num_frames - 1, end_f + int(0.15 * sr / hop))
    while search_end_f > start_f and rms[search_end_f] < tail_thresh:
        search_end_f -= 1

    final_start = (start_f * hop) / sr
    final_end = ((search_end_f + 1) * hop) / sr
    return final_start, final_end


def auto_create_regions(
    t: Transcribe,
    lead_pad_sec: float = 0.015,
    tail_pad_sec: float = 0.020,
    min_speed: float = 0.82,
    max_speed: float = 1.32,
) -> list[Region]:
    """
    Smart hybrid VAD + RMS envelope region creator:
    - Expands leading edge to catch soft Khmer syllables ("ម៉េច")
    - Cuts off trailing flat silence
    - Fits original English ref_wav duration within natural speed bounds
    """
    if not t.res_wav_path or not Path(t.res_wav_path).is_file():
        return []

    if t.ref_wav_path and Path(t.ref_wav_path).is_file():
        target_dur = float(sf.info(str(t.ref_wav_path)).duration)
    else:
        target_dur = float(t.end_sec) - float(t.start_sec)

    if target_dur <= 0.05:
        return []

    audio, sr = sf.read(str(t.res_wav_path), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    total_dur = len(audio) / sr

    audio_16k = (
        librosa.resample(audio, orig_sr=sr, target_sr=16000)
        if sr != 16000
        else audio
    )

    speech_chunks = get_speech_timestamps(
        audio_16k,
        vad_options=VadOptions(
            threshold=0.30,
            min_speech_duration_ms=60,
            min_silence_duration_ms=300,
            speech_pad_ms=0,
        ),
    )

    # Ignore isolated tiny leading noise blips (< 150ms followed by >= 180ms silence)
    if len(speech_chunks) > 1:
        first_dur = (speech_chunks[0]["end"] - speech_chunks[0]["start"]) / 16000.0
        gap_after = (speech_chunks[1]["start"] - speech_chunks[0]["end"]) / 16000.0
        if first_dur < 0.15 and gap_after >= 0.18:
            speech_chunks.pop(0)

    vad_start = (speech_chunks[0]["start"] / 16000.0) if speech_chunks else None
    vad_end = (speech_chunks[-1]["end"] / 16000.0) if speech_chunks else None

    refined = _refine_bounds_with_rms(audio, sr, vad_start, vad_end)
    if refined is None:
        t.speed = 1.0
        t.regions = []
        return []

    raw_start, raw_end = refined
    trim_start = round(max(0.0, raw_start - lead_pad_sec), 4)
    trim_end = round(min(total_dur, raw_end + tail_pad_sec), 4)
    speech_dur = max(0.05, trim_end - trim_start)

    raw_speed = speech_dur / target_dur
    exact_speed = round(max(min_speed, min(max_speed, raw_speed)), 4)

    region = Region(
        id=f"region-{uuid.uuid4().hex[:10]}",
        start=trim_start,
        end=trim_end,
        speed=exact_speed,
    )

    t.speed = 1.0
    t.regions = [region]
    return t.regions
