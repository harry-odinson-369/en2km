import src.services.stt as stt
import src.services.tsl as tsl
import src.services.tts as tts
import src.services.uvr as uvr

import src.utils.path as pathutils
from typing import Optional, Any
from pathlib import Path
from collections.abc import Callable
import json
import src.utils.video as video


class EventArgs:
    state: str = "idle"
    step: str = "unknown"
    error: Optional[str] = None

    def __init__(
        self, state: str = "idle", step: str = "unknown", error: Optional[str] = None
    ) -> None:
        self.state = state
        self.step = step
        self.error = error


type EventCallback = Callable[[EventArgs], None]


def _callevent(
    fn: EventCallback | None = None, payload: EventArgs | None = None
) -> None:
    if fn is None:
        return
    fn(payload or EventArgs())


def generate(
    videofile: Optional[str | Path],
    event: Optional[EventCallback] = None,
    cache: Optional[bool] = None,
) -> dict[str, Any] | None:
    file = pathutils.validate_file_path(videofile)

    if file is None:
        raise ValueError(
            "the videofile must be provided! but receive None or no file exist!"
        )

    output = pathutils.get_output_dir(file)
    output.mkdir(parents=True, exist_ok=True)

    gen_writer = Path(output).joinpath("generated.json")

    if cache == True:
        if gen_writer.exists():
            data = gen_writer.read_text(encoding="utf-8")
            return json.loads(data)
        else:
            raise FileNotFoundError("No cache found!")

    if cache is None:
        if gen_writer.exists():
            data = gen_writer.read_text(encoding="utf-8")
            return json.loads(data)

    event_args = EventArgs(state="progress", step="extract_audio")
    _callevent(event, event_args)

    audio_file = video.get_audio_only(file, output / "audio.wav")

    print(audio_file)
