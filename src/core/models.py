import json
from typing import Any, Optional
from src.utils.utils import to_key


class EventArgs:
    state: str = "idle"
    step: str = "unknown"
    error: Optional[str] = None
    data: Optional[Any] = None

    def __init__(
        self,
        state: str = "idle",
        step: str = "unknown",
        error: Optional[str] = None,
        data: Optional[Any] = None,
    ) -> None:
        self.state = state
        self.step = step
        self.error = error
        self.data = data


class Transcribe:
    index: int
    start_sec: float
    end_sec: float
    duration_sec: float
    ref_wav_path: str
    text: str
    target: str

    def __init__(
        self,
        index: int,
        start_sec: float,
        end_sec: float,
        duration_sec: float,
        ref_wav_path: str,
        text: str,
        target: str,
    ):
        self.index = index
        self.start_sec = start_sec
        self.end_sec = end_sec
        self.duration_sec = duration_sec
        self.ref_wav_path = ref_wav_path
        self.text = text
        self.target = target

    @staticmethod
    def parse(source: dict[str, Any] | str):
        data: dict[str, Any] = {}
        if isinstance(source, str):
            data = json.loads(source)
        elif isinstance(source, dict):
            data = source
        else:
            raise TypeError(f"Expected dict or JSON str, got {type(source).__name__}")

        start_sec = float(data.get("start_sec", 0.0))
        end_sec = float(data.get("end_sec", 0.0))
        duration_raw = data.get("duration_sec")
        duration_sec = (
            float(duration_raw)
            if duration_raw is not None
            else max(0.0, end_sec - start_sec)
        )

        return Transcribe(
            index=int(data.get("index", 0)),
            start_sec=start_sec,
            end_sec=end_sec,
            duration_sec=duration_sec,
            ref_wav_path=data.get("ref_wav_path", ""),
            text=data.get("text", ""),
            target=data.get("target", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "start_sec": self.start_sec,
            "end_sec": self.end_sec,
            "duration_sec": self.duration_sec,
            "ref_wav_path": self.ref_wav_path,
            "text": self.text,
            "target": self.target,
        }

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def __repr__(self) -> str:
        return (
            f"Transcribe(index={self.index!r}, start_sec={self.start_sec!r}, "
            f"end_sec={self.end_sec!r}, duration_sec={self.duration_sec!r}, "
            f"ref_wav_path={self.ref_wav_path!r}, text={self.text!r}, target={self.target!r})"
        )


class Video:
    key: str
    path: str
    event: EventArgs | None = None
    audio_path: str | None = None
    video_path: str | None = None
    video_vocals_path: str | None = None
    instrumental_path: str | None = None
    vocals_path: str | None = None
    transcribe: dict[int, Transcribe] | None = None

    def __init__(
        self,
        key: str,
        path: str,
        event: EventArgs | None = None,
        audio_path: str | None = None,
        video_path: str | None = None,
        video_vocals_path: str | None = None,
        instrumental_path: str | None = None,
        vocals_path: str | None = None,
        transcribe: dict[int, Transcribe] | None = None,
    ) -> None:
        self.key = key
        self.path = path
        self.event = event
        self.audio_path = audio_path
        self.video_path = video_path
        self.video_vocals_path = video_vocals_path
        self.instrumental_path = instrumental_path
        self.vocals_path = vocals_path
        self.transcribe = transcribe

    @property
    def isNone(self) -> bool:
        return self.key == "___" and self.path == ""

    @classmethod
    def empty(cls):
        return cls(key="___", path="")

    @staticmethod
    def parse(source: dict[str, Any] | str, event: EventArgs | None = None):
        if isinstance(source, str):
            data = json.loads(source)
        elif isinstance(source, dict):
            data = source
        else:
            raise TypeError(f"Expected dict or JSON str, got {type(source).__name__}")

        if not isinstance(data, dict):
            raise ValueError("Parsed JSON source must be a dict")

        path = data.get("path", "")
        key = data.get("key") or to_key(path)

        video = Video(
            key=key,
            path=path,
            event=event,
            audio_path=data.get("audio_path"),
            video_path=data.get("video_path"),
            video_vocals_path=data.get("video_vocals_path"),
            instrumental_path=data.get("instrumental_path"),
            vocals_path=data.get("vocals_path"),
        )

        trans: dict[str, dict[str, Any]] = data.get("transcribe", {})
        if trans:
            transcribe: dict[int, Transcribe] = {}
            transcribe.update([(int(k), Transcribe.parse(v)) for k, v in trans.items()])
            video.transcribe = transcribe
        return video

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "key": self.key,
            "path": self.path,
            "audio_path": self.audio_path,
            "video_path": self.video_path,
            "video_vocals_path": self.video_vocals_path,
            "instrumental_path": self.instrumental_path,
            "vocals_path": self.vocals_path,
        }
        if self.transcribe:
            trans: dict[str, dict[str, Any]] = {}
            trans.update([(str(k), v.to_dict()) for k, v in self.transcribe.items()])
            payload["transcribe"] = trans
        return payload

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def __repr__(self) -> str:
        return (
            f"Video(key={self.key!r}, path={self.path!r}, "
            f"audio_path={self.audio_path!r}, video_path={self.video_path!r}, "
            f"isNone={self.isNone})"
        )
