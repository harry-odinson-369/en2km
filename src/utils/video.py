import subprocess
from pathlib import Path
from typing import Optional
import src.utils.path as pathutils


def ffmpeg(args: list[str] | None = None) -> subprocess.CompletedProcess:
    cmd_args = args or []
    exec_dir = pathutils.get_app_dir() / "__bin__" / "ffmpeg.exe"
    return subprocess.run([str(exec_dir), *cmd_args])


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
