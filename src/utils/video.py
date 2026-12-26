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
    cmd = ["-y", "-i", str(input), "-ar", "44100", "-ac", "2"]
    if speed is not None and speed != 1.0:
        cmd.extend(["-filter:a", f"atempo={speed}"])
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


def __build_wavs(
    trans: dict[int, Transcribe],
    temp_path: Path,
    total_duration: float | None = None,
) -> tuple[str, list[Path]]:
    wavs: list[Path] = []
    cursor_sec = 0.0
    for idx, t in sorted(trans.items(), key=lambda x: int(x[0])):
        temp_dir = temp_path / f"{idx}"
        temp_dir.mkdir(exist_ok=True)
        seg_wav: Path | None = None

        gap = float(t.start_sec) - cursor_sec

        if gap > 0.005:
            gap_wav = temp_dir / f"gap_{idx}.wav"
            make_silence(gap, gap_wav)
            wavs.append(gap_wav)
            cursor_sec += gap

        if t.res_wav_path and t.enabled_target:
            if len(t.regions) > 0:
                reg_outs: list[Path] = []
                for rdx, r in enumerate(t.regions):
                    out = temp_dir / f"region_{rdx}.wav"
                    cmd = [
                        "-y",
                        "-i",
                        t.res_wav_path,
                        "-ss",
                        f"{r.start}",
                        "-to",
                        f"{r.end}",
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                    ]
                    if r.speed != 1.0:
                        cmd.extend(["-filter:a", f"atempo={r.speed}"])
                    elif t.speed != 1.0:
                        cmd.extend(["-filter:a", f"atempo={t.speed}"])
                    cmd.append(str(out))
                    _, _ = ffmpeg(cmd)
                    reg_outs.append(out)
                files_txt = temp_dir / "wavs.txt"
                text = ""
                for o in reg_outs:
                    text = text + f"file '{str(o)}'\n"
                files_txt.write_text(text, encoding="utf-8")
                r_out = temp_dir / Path(t.res_wav_path).name
                ok, error = combine_audios(files_txt, r_out)
                if ok == False:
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

        if seg_wav:
            wavs.append(seg_wav)
        else:
            seg_wav = temp_dir / f"ref_{idx}.wav"
            make_silence(t.end_sec - t.start_sec, seg_wav)
            wavs.append(seg_wav)

        seg_dur = sf.info(str(seg_wav)).duration
        cursor_sec += seg_dur

    if total_duration is not None and total_duration - cursor_sec > 0.005:
        tail_wav = temp_path / "gap_tail.wav"
        make_silence(total_duration - cursor_sec, tail_wav)
        wavs.append(tail_wav)

    text = ""
    for w in wavs:
        text = text + f"file '{str(w)}'\n"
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
    video_output = pathutils.get_output_dir(video_file, include_folder_name=False) / video_file.name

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

    audio_ok, audio_error = mix_audios(vocals_wav, video.instrumental_path, audio_wav) # type: ignore
    if not audio_ok:
        raise RuntimeError(f"Failed to reassemble audios: {audio_error}")

    event_args.step = "Reassemble video & audio"
    call_event(event, event_args)

    output = combine(video.video_path, audio_wav, video_output) # type: ignore

    event_args.state = "done"
    event_args.step = ""
    event_args.data = output
    call_event(event, event_args)

    return video_output
    
    