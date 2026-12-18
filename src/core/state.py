from src.core.models import Video

videos: dict[str, Video] = {}

current_video: Video | None = None


def get_current_video() -> Video:
    return (
        videos[current_video.key]
        if current_video is not None and current_video.key in videos
        else Video(key="___", path="")
    )
