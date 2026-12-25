from nicegui import ui
from collections.abc import Callable
from typing import Any
import src.core.state as state
from pathlib import Path
import src.components.layout_videos as lv
from src.models.video import Video

type Callback = Callable[[], Any] | None

refresh_ui: Callback = None


def trigger_refresh_ui():
    if refresh_ui:
        refresh_ui()


class Layout(ui.splitter):

    def __init__(
        self,
        videos: Callback = None,
        transcribes: Callback = None,
        texts: Callback = None,
        audios: Callback = None,
        video: Callback = None,
        actions: Callback = None,
    ):
        super().__init__(value=15)
        self.videos = videos
        self.transcribes = transcribes
        self.texts = texts
        self.audios = audios
        self.video = video
        self.actions = actions
        self.classes("w-full h-screen bg-slate-900/70")
        self.props('before-class="p-0 gap-0" after-class="p-0 gap-0"')

        global refresh_ui
        refresh_ui = self.render_transcribes_workspace.refresh

        with self.before:
            if self.videos:
                self.videos()

        with self.after:
            self.render_transcribes_workspace()

    @ui.refreshable_method
    def render_transcribes_workspace(self):
        cv = state.cv()

        if cv is None:
            with ui.column().classes("m-auto items-center"):
                ui.label("Welcome to EN2KM!").classes(
                    "font-mono font-bold text-4xl text-white"
                )
                ui.label("Please import/select the video!").classes(
                    "text-base text-gray-400 text-center"
                )
            return

        path = Path(cv.path)

        with ui.row(align_items="center").classes(
            "p-2 w-full h-9 justify-between flex-nowrap"
        ):
            ui.label(path.name).classes("line-clamp-1")
            if cv.transcribe and self.actions:
                self.actions()

        ui.separator().props("dense")

        if cv.transcribe is None:
            if cv.event and cv.event.state != "done":
                with ui.column().classes("m-auto w-3/12"):
                    ui.linear_progress(show_value=False, color="blue-500").props(
                        "indeterminate"
                    )
                    ui.label(cv.event.step).classes("text-sm text-gray-400 m-0 p-0")
            else:
                with ui.column().classes("m-auto items-center justify-center"):
                    ui.label(f"{path.name} has no transcribe!").classes(
                        "text-base m-auto text-gray-400"
                    )
                    ui.label("Generate").classes(
                        "px-8 py-2 cursor-pointer bg-blue-500 rounded-xl"
                    ).on("click", lambda _, v=cv: self.generate(v))
            return

        with ui.splitter(value=15).classes("w-full h-full") as spl:
            with spl.before:
                if self.transcribes:
                    self.transcribes()
            with spl.after:
                with ui.splitter(value=70).classes("w-full h-full") as spl2:
                    with spl2.before:
                        with ui.splitter(value=50, horizontal=True).classes(
                            "w-full h-full"
                        ) as spl1:
                            with spl1.before:
                                if self.texts:
                                    self.texts()
                            with spl1.after:
                                if self.audios:
                                    self.audios()
                    with spl2.after:
                        if self.video:
                            self.video()

    async def generate(self, v: Video):
        await lv.trigger_generate_transcribe(v)