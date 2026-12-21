import src.services.stt as stt
import src.services.uvr as uvr
import src.services.tsl as tsl
import src.services.tts as tts

import src.core.state as state

import src.utils.path as pathutils
from typing import Optional, Any
from pathlib import Path
from collections.abc import Callable
import json
import src.utils.video as video
from src.models.video import Video
from src.models.event import EventArgs
from src.utils.utils import to_key, save_generated
import threading
from src.models.transcribe import Transcribe
from nicegui import ui

locker = threading.Lock()

type EventCallback[T] = Callable[[EventArgs[T]], None]
type EventCallbackLoop[int, T] = Callable[[int, T], None]

is_generating_all_trans: bool = False


def _callevent(
    fn: EventCallback | None = None, payload: EventArgs | None = None
) -> None:
    if fn is None:
        return
    fn(payload or EventArgs())


def generate(
    videofile: Optional[str | Path],
    event: Optional[EventCallback[Video]] = None,
    cache: Optional[bool] = None,
    no_error: Optional[bool] = None,
    with_translate: Optional[bool] = None,
) -> Video | None:
    if locker.locked():
        ui.notify("Generator is currently busy!")
        raise TimeoutError("Generator is currently busy!")
    with locker:
        result = _generate(videofile, event, cache, no_error, with_translate)
    return result


def generate_khmer_audio(tran: Transcribe, event: EventCallback[str] | None = None):
    if locker.locked():
        ui.notify("Generator is currently busy!")
        raise TimeoutError("Generator is currently busy!")
    with locker:
        result = _generate_khmer_audio(tran, event)
    return result


def generate_all_khmer_audio(
    trans: dict[int, Transcribe],
    event: EventCallbackLoop[int, EventArgs[Transcribe]],
    update: Callable[[], None] | None = None,
):
    if locker.locked():
        ui.notify("Generator is currently busy!")
        raise TimeoutError("Generator is currently busy!")

    global is_generating_all_trans
    is_generating_all_trans = True

    for tran in trans.items():
        if len(tran[1].target) == 0:
            continue
        tran[1].res_wav_path = None
        tran[1].event = EventArgs[str](state="idle", step="Pending")
    
    if update:
        update()

    with locker:
        for _, tran in enumerate(trans.items()):

            if len(tran[1].target) == 0:
                continue

            if tran[1].res_wav_path is not None:
                event_args = EventArgs[Transcribe](state="done", step="")
                event_args.data = tran[1]
                event(tran[1].index, event_args)
                continue

            def _cb(e: EventArgs[str]):
                event_args = EventArgs[Transcribe](state=e.state, step=e.step)
                if tran[1].event:
                    tran[1].event.state = e.state
                    tran[1].event.step = e.step
                if e.state == "done":
                    tran[1].res_wav_path = e.data
                    event_args.data = tran[1]
                event(tran[1].index, event_args)

            _generate_khmer_audio(tran[1], _cb)

    is_generating_all_trans = False
    if update:
        update()


def _generate_khmer_audio(tran: Transcribe, event: EventCallback[str] | None = None):
    vid = state.videos[tran.video_key]
    output = pathutils.get_output_dir(vid.path) / "res_wavs"
    output.mkdir(parents=True, exist_ok=True)
    out_file = output / f"res_wav_{tran.index}.wav"
    event_args = EventArgs[str](state="progress", step="Warming up TTS engine")
    _callevent(event, event_args)
    tts.warmup()
    event_args.step = "Generating khmer audio"
    _callevent(event, event_args)
    result = tts.generate(
        text=tran.target,
        output=out_file,
        prompt_text=tran.text,
        prompt_wav=tran.ref_wav_path,
        ref_wav=tran.ref_wav_path,
    )
    event_args.state = "done"
    event_args.step = ""
    event_args.data = result
    _callevent(event, event_args)
    return result


def _generate(
    videofile: Optional[str | Path],
    event: Optional[EventCallback[Video]] = None,
    cache: Optional[bool] = None,
    no_error: Optional[bool] = None,
    with_translate: Optional[bool] = None,
) -> Video | None:
    file = pathutils.validate_file_path(videofile)

    event_args = EventArgs(state="progress", step="Loading cache")

    if file is None:
        if no_error != True:
            raise ValueError(
                "the videofile must be provided! but receive None or no file exist!"
            )
        return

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
            return Video.parse(res)
        else:
            if no_error != True:
                raise FileNotFoundError("No cache found!")
            return

    if cache is None:
        if gen_writer.exists():
            data = gen_writer.read_text(encoding="utf-8")
            res = json.loads(data)
            event_args.state = "done"
            event_args.step = "Cache found"
            event_args.data = res
            _callevent(event, event_args)
            return Video.parse(res)

    event_args.step = "Extracting audio"
    _callevent(event, event_args)

    audio_file = video.get_audio_only(file, output / "audio.wav")

    event_args.step = "Warming up UVR engine"
    _callevent(event, event_args)
    uvr.warmup()
    event_args.step = "Extracting vocals"
    _callevent(event, event_args)
    uvr_results = uvr.separate(audio_file, "audio", output)

    vocals = uvr_results["vocals"]
    instrumental = uvr_results["instrumental"]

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

    event_args.step = "Warming up STT engine"
    _callevent(event, event_args)
    stt.warmup()

    event_args.step = "Generating video transcription"
    _callevent(event, event_args)
    stt_results = stt.transcribe(vocals, output_dir=output)

    for _, v in stt_results.items():
        v.video_key = video_obj.key

    if with_translate == True:
        try:
            event_args.step = "Translating transcribe"
            dictionary: dict[int, dict[str, Any]] = {}
            for _, v in stt_results.items():
                dictionary[v.index] = {"key": v.video_key, "text": v.text, "target": ""}
            text = json.dumps(dictionary, ensure_ascii=False, indent=2)
            results: dict[str, Any] | None = tsl.translate(text)
            if results is not None:
                for k, v in results.items():
                    if isinstance(v, dict):
                        target = v.get("target", None)
                        if target:
                            stt_results[int(k)].target = target
        except:
            print("")

    video_obj.transcribe = stt_results

    save_generated(video_obj.to_dict())

    event_args.state = "done"
    event_args.step = ""
    event_args.error = None
    event_args.data = video_obj
    _callevent(event, event_args)

    return video_obj
