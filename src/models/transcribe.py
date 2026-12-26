from typing import Any
import json
from src.models.event import EventArgs
from src.models.region import RegionSegment


class Transcribe:
    index: int
    start_sec: float
    end_sec: float
    duration_sec: float
    ref_wav_path: str
    res_wav_path: str | None
    control: str
    text: str
    target: str
    video_key: str
    event: EventArgs[str] | None = None
    regions: list[RegionSegment] = []
    speed: float = 1.0
    enabled_text: bool = True
    enabled_target: bool = True
    ultimate_clone: bool = True

    def __init__(
        self,
        index: int,
        start_sec: float,
        end_sec: float,
        duration_sec: float,
        ref_wav_path: str,
        res_wav_path: str | None,
        control: str,
        text: str,
        target: str,
        video_key: str,
        event: EventArgs[str] | None = None,
        regions: list[RegionSegment] = [],
        speed: float = 1.0,
        enabled_text: bool = True,
        enabled_target: bool = True,
        ultimate_clone: bool = True,
    ):
        self.index = index
        self.start_sec = start_sec
        self.end_sec = end_sec
        self.duration_sec = duration_sec
        self.ref_wav_path = ref_wav_path
        self.res_wav_path = res_wav_path
        self.control = control
        self.text = text
        self.target = target
        self.video_key = video_key
        self.event = event
        self.regions = regions
        self.speed = speed
        self.enabled_text = enabled_text
        self.enabled_target = enabled_target
        self.ultimate_clone = ultimate_clone

    @staticmethod
    def parse(source: dict[str, Any] | str, video_key: str | None = None):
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

        regs: list[RegionSegment] = []

        raw_regs = data.get("regions", None)

        if raw_regs is not None:
            for r in raw_regs:
                regs.append(RegionSegment.parse(r))

        return Transcribe(
            index=int(data.get("index", 0)),
            start_sec=start_sec,
            end_sec=end_sec,
            duration_sec=duration_sec,
            ref_wav_path=data.get("ref_wav_path", ""),
            res_wav_path=data.get("res_wav_path", None),
            control=data.get("control", ""),
            text=data.get("text", ""),
            target=data.get("target", ""),
            video_key=video_key or data.get("video_key", "___"),
            regions=regs,
            speed=data.get("speed", 1.0),
            enabled_text=data.get("enabled_text", True),
            enabled_target=data.get("enabled_target", True),
            ultimate_clone=data.get("ultimate_clone", True),
        )

    def to_dict(self) -> dict[str, Any]:
        regs: list[dict[str, Any]] = []
        for r in self.regions:
            regs.append(r.to_dict())
        return {
            "index": self.index,
            "start_sec": self.start_sec,
            "end_sec": self.end_sec,
            "duration_sec": self.duration_sec,
            "ref_wav_path": self.ref_wav_path,
            "res_wav_path": self.res_wav_path,
            "control": self.control,
            "text": self.text,
            "target": self.target,
            "video_key": self.video_key,
            "speed": self.speed,
            "enabled_text": self.enabled_text,
            "enabled_target": self.enabled_target,
            "ultimate_clone": self.ultimate_clone,
            "regions": regs,
        }

    def to_json(self, *, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def __repr__(self) -> str:
        return (
            f"Transcribe(index={self.index!r}, start_sec={self.start_sec!r}, "
            f"end_sec={self.end_sec!r}, duration_sec={self.duration_sec!r}, "
            f"ref_wav_path={self.ref_wav_path!r}, text={self.text!r}, target={self.target!r})"
            f"control={self.control!r}"
        )
