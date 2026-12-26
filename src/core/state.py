from src.models.video import Video
from src.models.transcribe import Transcribe

working_dir = "."

videos: dict[str, Video] = {}

current_video: Video | None = None
current_transcribe: Transcribe | None = None


def cv() -> Video | None:
    if current_video is None:
        return None
    return videos.get(current_video.key)


def ct() -> Transcribe | None:
    if current_transcribe is None:
        return None
    vid = cv()
    if vid is None or vid.transcribe is None:
        return None
    return vid.transcribe.get(current_transcribe.index)
