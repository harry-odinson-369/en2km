from nicegui import ui
import src.core.state as state
from collections.abc import Callable

refresh_list: Callable[[], object] | None = None


def trigger_refresh_list() -> None:
    if refresh_list is not None:
        refresh_list()


class Transcribe(ui.element):

    def __init__(self):
        super().__init__(tag="div")

        global refresh_list
        refresh_list = self.render_list.refresh

        self.classes(
            "p-0 m-0 gap-0 leading-none w-full h-full flex flex-col min-h-0 overflow-hidden"
        )

        with self:
            with ui.row(align_items="center", wrap=False).classes(
                "w-full justify-between p-2 shrink-0"
            ):
                ui.label("Transcribe").classes("font-bold")
                ui.icon("edit").classes(
                    "text-lg hover:bg-blue-500 hover:text-white duration-300 rounded-md cursor-pointer"
                )

            with ui.scroll_area().props(
                'content-style="width: 100%; max-width: 100%; padding: 0;"'
            ).classes("w-full flex-1 min-h-0 p-0 overflow-x-hidden"):
                self.render_list()

    @ui.refreshable_method
    def render_list(self) -> None:
        video = state.get_current_video()
        if video.isNone:
            with ui.column().classes("w-full items-center gap-1 mt-12 p-2"):
                ui.label("No selected video").classes("text-sm text-gray-500 m-0 p-0")
            return

        if video.event is None:
            with ui.column().classes("w-full items-center gap-1 mt-12 p-2"):
                ui.label("No transcribe").classes("text-sm text-gray-500 m-0 p-0")

        if video.event and video.event.state != "done":
            with ui.column().classes("w-full items-start gap-1 mt-12 p-2"):
                ui.label(video.event.step).classes("text-sm text-gray-500 m-0 p-0")
                ui.linear_progress(show_value=False, color="blue-500").props('indeterminate')

@ui.refreshable
def transcribe_ui() -> None:
    Transcribe()
