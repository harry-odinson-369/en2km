from src.utils.setup import setup

setup()

from nicegui import ui
import sys
from src.utils.css import load_css
from src.components.layout import Layout
from src.components.videos import videos_ui
from src.components.transcribe import Transcribe

@ui.page("/")
def index() -> None:
    main()


@ui.refreshable
def main():
    load_css()
    ui.query(".nicegui-content").classes("p-0 gap-0")
    Layout(videos=videos_ui, transcribe=Transcribe)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="DUB Studio",
        reload=not getattr(sys, "frozen", False),
    )
