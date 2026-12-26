from src.utils.setup import setup

setup()

from nicegui import ui, app
import sys
from src.services.file import register_file_serve
import src.utils.css as css
import src.core.state as state
from src.js.loader import register_files_assets, register_wavform_js

from src.components.layout import Layout
from src.components.layout_videos import videos_ui
from src.components.layout_transcribes import transcribe_ui
from src.components.layout_texts import text_preview_ui
from src.components.layout_audios import audio_preview_ui
from src.components.layout_video import video_preview_ui
from src.components.layout_actions import actions_row

state.working_dir = "D:/Drama"

register_file_serve(app)
register_files_assets(app)
register_wavform_js()


@ui.page("/")
def index() -> None:
    main()


@ui.refreshable
def main():
    ui.dark_mode(value=True)
    css.load_css()
    ui.query(".nicegui-content").classes("p-0 gap-0")
    Layout(
        videos=videos_ui,
        transcribes=transcribe_ui,
        texts=text_preview_ui,
        audios=audio_preview_ui,
        video=video_preview_ui,
        actions=actions_row,
    )


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="DUB Studio",
        reload=getattr(sys, "frozen", False) == False,
    )
