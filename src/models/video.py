from src.models.event import EventArgs
from src.models.transcribe import Transcribe
from typing import Any
import json
from src.utils.utils import to_key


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
            transcribe.update(
                [(int(k), Transcribe.parse(v, video.key)) for k, v in trans.items()]
            )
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
            "Video("
            f"key={self.key!r},"
            f"path={self.path!r},"
            f"audio_path={self.audio_path!r},"
            f"video_path={self.video_path!r},"
            f"transcribe={self.transcribe},"
            ")"
        )
