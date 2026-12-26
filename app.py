import src.utils.setup as setup

setup.setup()

import sys
from nicegui import ui, app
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

TITLE = "EN2KM STUDIO"
IS_RELOAD = not getattr(sys, "frozen", False)
state.working_dir = "D:/Drama"

register_file_serve(app)
register_files_assets(app)
register_wavform_js()


@ui.page("/")
def index() -> None:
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
        title=TITLE,
        reload=IS_RELOAD,
    )
