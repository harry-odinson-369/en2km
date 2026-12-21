from nicegui import ui
from collections.abc import Callable
import src.core.state as state

refresh_text: Callable[[], object] | None = None


def trigger_refresh_text() -> None:
    if refresh_text is not None:
        refresh_text()


class TextPreview(ui.element):

    def __init__(self):
        super().__init__()

        global refresh_text
        refresh_text = self.render_text.refresh

        self.classes("w-full h-full")

        with self:
            self.render_text()

    @ui.refreshable_method
    def render_text(self):
        tran = state.ct()

        with ui.splitter(value=50, horizontal=True) as spl2:
            spl2.props("before-class=overflow-hidden after-class=overflow-hidden")
            spl2.classes("w-full h-full")
            with spl2.before:
                with ui.column().classes("w-full h-full gap-0 p-2 flex-nowrap"):
                    ui.label("English").classes("font-bold leading-tight shrink-0 mb-2")
                    if tran is not None:
                        ui.textarea().bind_value(tran, "text").props(
                            "borderless outlined"
                        ).classes("w-full fit-textarea bg-black text-white")
                    else:
                        with ui.row(align_items="center").classes(
                            "w-full justify-center my-auto pb-6"
                        ):
                            ui.label("No selected transcribe").classes(
                                "text-sm text-gray-400 m-0 p-0"
                            )
            with spl2.after:
                with ui.column().classes("w-full h-full gap-0 p-2 flex-nowrap"):
                    ui.label("Khmer").classes("font-bold leading-tight shrink-0 mb-2")
                    if tran is not None:
                        ui.textarea().bind_value(tran, "target").props(
                            "borderless outlined"
                        ).classes("w-full fit-textarea bg-black text-white")
                    else:
                        with ui.row(align_items="center").classes(
                            "w-full justify-center my-auto pb-6"
                        ):
                            ui.label("No selected transcribe").classes(
                                "text-sm text-gray-400 m-0 p-0"
                            )


@ui.refreshable
def text_preview_ui():
    TextPreview()
