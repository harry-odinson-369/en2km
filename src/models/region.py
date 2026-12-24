from typing import Any


class RegionSegment:
    def __init__(self, id: str, start: float, end: float, speed: float = 1.0):
        self.id = id
        self.start = start
        self.end = end
        self.speed = speed

    @staticmethod
    def parse(source: dict[str, Any]):
        return RegionSegment(
            id=source.get("id", ""),
            start=source.get("start", 0),
            end=source.get("end", 0),
            speed=source.get("speed", 1.0),
        )

    def to_dict(self):
        return {
            "id": self.id,
            "start": self.start,
            "end": self.end,
            "speed": self.speed,
        }

    def __repr__(self) -> str:
        return f'RegionSegment(id="{self.id}", start={self.start}, end={self.end}, speed={self.speed})'


def parse_regions(s: list[dict[str, Any]] = []):
    segs = []
    for k in s:
        segs.append(RegionSegment.parse(k))
    return segs
