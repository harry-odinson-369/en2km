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
from src.core.models import Video, EventArgs
from src.utils.utils import to_key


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

    event_args = EventArgs(state="progress", step="Loading cache")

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
            res = json.loads(data)
            event_args.state = "done"
            event_args.step = "Cache found"
            event_args.data = res
            _callevent(event, event_args)
            return res
        else:
            raise FileNotFoundError("No cache found!")

    if cache is None:
        if gen_writer.exists():
            data = gen_writer.read_text(encoding="utf-8")
            res = json.loads(data)
            event_args.state = "done"
            event_args.step = "Cache found"
            event_args.data = res
            _callevent(event, event_args)
            return res

    event_args.step = "Extracting audio"
    _callevent(event, event_args)

    audio_file = video.get_audio_only(file, output / "audio.wav")

    event_args.step = "Extracting vocals"
    _callevent(event, event_args)

    uvr.warmup()
    uvr_results = uvr.separate(audio_file, "audio", output)

    vocals = uvr_results['vocals']
    instrumental = uvr_results['instrumental']

    event_args.step = "Extracting video"
    _callevent(event, event_args)

    video_file = video.get_video_only(file, output / "video.mp4")

    event_args.step = "Reassemble video & vocals"
    _callevent(event, event_args)

    video_vocals = video.combine(video_file, vocals, output / "vocals_video.mp4")

    video_obj = Video(
        key=to_key(file),
        path=file,
        audio_path=audio_file,
        video_path=video_file,
        vocals_path=vocals,
        instrumental_path=instrumental,
        video_vocals_path=video_vocals,
    )

    event_args.step = "Generating video transcription"

    stt.warmup()
    stt_results = stt.transcribe(vocals, output_dir=output)

    video_obj.transcribe = stt_results

    print(len(video_obj.transcribe))


