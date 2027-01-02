import subprocess
from pathlib import Path
from typing import Optional, Any
import src.utils.path as pathutils
from src.models.video import Video
from src.models.transcribe import Transcribe
import soundfile as sf
from collections.abc import Callable
from src.models.event import EventArgs, call_event, EventCallback


def ffmpeg(args: list[str] | None = None) -> tuple[bool, str]:
    cmd_args = args or []
    exec_dir = pathutils.get_app_dir() / "__bin__" / "ffmpeg.exe"
    result = subprocess.run(
        [str(exec_dir), "-y", "-hide_banner", "-loglevel", "error", *cmd_args],
        capture_output=True,
        text=True,
    )
    success = result.returncode == 0
    return success, result.stderr.strip()


def get_audio_only(input: str | Path, output: Optional[str | Path] = None):
    output_dir = pathutils.resolve_output_file(output)
    ffmpeg(["-y", "-i", str(input), output_dir])
    return output_dir


def get_video_only(input: str | Path, output: Optional[str | Path] = None):
    output_dir = pathutils.resolve_output_file(output, "mp4")
    ffmpeg(["-y", "-i", str(input), "-an", "-c:v", "copy", output_dir])
    return output_dir


def combine(video: str | Path, audio: str | Path, output: Optional[str | Path] = None):
    output_dir = pathutils.resolve_output_file(output, "mp4")
    ffmpeg(
        [
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            output_dir,
        ]
    )
    return output_dir


def combine_audios(files_txt: str | Path, output: str | Path):
    return ffmpeg(
        [
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(files_txt),
            "-c",
            "copy",
            str(output),
        ]
    )


def resample_audio(input: str | Path, output: str | Path, speed: float | None = None):
    cmd = [
        "-y",
        "-i",
        str(input),
        "-ar",
        "44100",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
    ]
    if speed is not None and speed != 1.0:
        cmd.extend(["-filter:a", _build_atempo_chain(speed)])
    cmd.append(str(output))
    return ffmpeg(cmd)


def mix_audios(
    vocals_wav: str | Path, instrumental_wav: str | Path, output_wav: str | Path
):
    """Overlay vocals and instrumental simultaneously without lowering volume."""
    return ffmpeg(
        [
            "-y",
            "-i",
            str(vocals_wav),
            "-i",
            str(instrumental_wav),
            "-filter_complex",
            "[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[out]",
            "-map",
            "[out]",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(output_wav),
        ]
    )


def make_silence(duration_sec: float, out_wav: str | Path):
    ffmpeg(
        [
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=stereo",
            "-t",
            f"{duration_sec:.6f}",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )


def _build_atempo_chain(speed: float) -> str:
    parts: list[str] = []
    rem = float(speed)
    while rem > 2.0:
        parts.append("atempo=2.0")
        rem /= 2.0
    while rem < 0.5:
        parts.append("atempo=0.5")
        rem /= 0.5
    parts.append(f"atempo={rem:.6f}")
    return ",".join(parts)


def __build_wavs(
    trans: dict[int, Transcribe],
    temp_path: Path,
    total_duration: float | None = None,
) -> tuple[str, list[Path]]:
    wavs: list[Path] = []
    cursor_sec = 0.0
    sorted_items = sorted(trans.items(), key=lambda x: int(x[0]))

    for list_pos, (idx, t) in enumerate(sorted_items):
        temp_dir = temp_path / f"{idx}"
        temp_dir.mkdir(exist_ok=True)
        seg_wav: Path | None = None

        target_start = float(t.start_sec)
        gap = target_start - cursor_sec

        # Fill silence up to this segment's exact start_sec
        if gap > 0.005:
            gap_wav = temp_dir / f"gap_{idx}.wav"
            make_silence(gap, gap_wav)
            wavs.append(gap_wav)
            cursor_sec += gap

        # Calculate maximum allowed duration before the next segment starts (prevents drift)
        next_start = (
            float(sorted_items[list_pos + 1][1].start_sec)
            if list_pos + 1 < len(sorted_items)
            else total_duration
        )

        if t.res_wav_path and t.enabled_target:
            if len(t.regions) > 0:
                reg_outs: list[Path] = []
                for rdx, r in enumerate(t.regions):
                    out = temp_dir / f"region_{rdx}.wav"
                    effective_speed = r.speed if r.speed != 1.0 else t.speed

                    # FIX 1: Put -ss and -to BEFORE -i so FFmpeg trims input audio accurately
                    cmd = [
                        "-y",
                        "-ss",
                        f"{float(r.start):.4f}",
                        "-to",
                        f"{float(r.end):.4f}",
                        "-i",
                        str(t.res_wav_path),
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                        "-c:a",
                        "pcm_s16le",
                    ]
                    if effective_speed != 1.0:
                        cmd.extend(["-filter:a", _build_atempo_chain(effective_speed)])
                    cmd.append(str(out))
                    ok_reg, err_reg = ffmpeg(cmd)
                    if not ok_reg:
                        raise RuntimeError(f"Region {rdx} trim failed: {err_reg}")
                    reg_outs.append(out)

                files_txt = temp_dir / "wavs.txt"
                files_txt.write_text(
                    "".join(f"file '{str(o)}'\n" for o in reg_outs),
                    encoding="utf-8",
                )
                r_out = temp_dir / Path(t.res_wav_path).name
                ok, error = combine_audios(files_txt, r_out)
                if not ok:
                    raise RuntimeError(str(error))
                files_txt.unlink(missing_ok=True)
                for ro in reg_outs:
                    ro.unlink(missing_ok=True)
                seg_wav = r_out
            else:
                seg_wav = temp_dir / f"res_{idx}.wav"
                _, _ = resample_audio(t.res_wav_path, seg_wav, t.speed)
        elif t.enabled_text:
            seg_wav = temp_dir / f"ref_{idx}.wav"
            _, _ = resample_audio(t.ref_wav_path, seg_wav)

        if not seg_wav or not seg_wav.exists():
            seg_wav = temp_dir / f"silence_{idx}.wav"
            make_silence(max(0.05, float(t.end_sec) - float(t.start_sec)), seg_wav)

        seg_dur = sf.info(str(seg_wav)).duration

        # FIX 2: If seg_wav extends past next segment's start_sec, trim excess tail so timeline never drifts
        if next_start is not None and (cursor_sec + seg_dur) > next_start:
            max_allowed = max(0.05, next_start - cursor_sec)
            clamped_wav = temp_dir / f"clamped_{idx}.wav"
            ffmpeg(
                [
                    "-y",
                    "-i",
                    str(seg_wav),
                    "-t",
                    f"{max_allowed:.4f}",
                    "-c",
                    "copy",
                    str(clamped_wav),
                ]
            )
            seg_wav = clamped_wav
            seg_dur = sf.info(str(seg_wav)).duration

        wavs.append(seg_wav)
        cursor_sec += seg_dur

    if total_duration is not None and total_duration - cursor_sec > 0.005:
        tail_wav = temp_path / "gap_tail.wav"
        make_silence(total_duration - cursor_sec, tail_wav)
        wavs.append(tail_wav)

    text = "".join(f"file '{str(w)}'\n" for w in wavs)
    return text, wavs


def export(video: Video, event: EventCallback[str] | None = None):
    if video.transcribe is None:
        raise RuntimeError("transcibe is None!")

    event_args = EventArgs[str](state="progress", step="Building vocals")
    call_event(event, event_args)

    video_file = Path(video.path)
    output_dir = pathutils.get_output_dir(video.path)
    temp_dir = output_dir / ".temp"
    vocals_wav = temp_dir / "vocals.wav"
    vocals_txt = temp_dir / "vocals.txt"
    audio_wav = temp_dir / "audio.wav"
    audio_txt = temp_dir / "audio.txt"
    video_output = (
        pathutils.get_output_dir(video_file, include_folder_name=False)
        / video_file.name
    )

    temp_dir.mkdir(parents=True, exist_ok=True)

    total_dur = sf.info(str(video.vocals_path)).duration
    vocals_raw_txt, _ = __build_wavs(video.transcribe, temp_dir, total_dur)
    vocals_txt.write_text(vocals_raw_txt, encoding="utf-8")
    audio_raw_txt = f"file '{str(vocals_wav)}'\nfile '{video.instrumental_path}'"
    audio_txt.write_text(audio_raw_txt, encoding="utf-8")

    vocals_ok, vocals_error = combine_audios(vocals_txt, vocals_wav)
    if not vocals_ok:
        raise RuntimeError(f"Failed to combine vocals: {vocals_error}")

    event_args.step = "Reassemble audios"
    call_event(event, event_args)

    audio_ok, audio_error = mix_audios(vocals_wav, video.instrumental_path, audio_wav)  # type: ignore
    if not audio_ok:
        raise RuntimeError(f"Failed to reassemble audios: {audio_error}")

    event_args.step = "Reassemble video & audio"
    call_event(event, event_args)

    output = combine(video.video_path, audio_wav, video_output)  # type: ignore

    event_args.state = "done"
    event_args.step = ""
    event_args.data = output
    call_event(event, event_args)

    return video_output
