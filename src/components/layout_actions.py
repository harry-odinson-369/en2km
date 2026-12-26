from nicegui import ui, context, run
from src.utils.video import export
import src.core.state as state
from src.models.event import EventArgs
from src.utils.utils import save_generated
from src.services.file import to_url_path


class ActionsRow(ui.row):

    def __init__(self):
        super().__init__(align_items="end")
        self.classes("justify-end overflow-y-hidden gap-1")

        with self:
            self.render_actions()

    @ui.refreshable_method
    def render_actions(self):
        cv = state.cv()
        if cv and cv.output_path:
            with ui.row(align_items="center").classes(
                "hover:bg-blue-500 duration-300 rounded-md px-2 cursor-pointer justify-center gap-1"
            ).on("click", self.preview):
                ui.icon("play_arrow").classes("text-lg")
                ui.label("Preview")

        with ui.row(align_items="center").classes(
            "hover:bg-blue-500 duration-300 rounded-md px-2 cursor-pointer justify-center gap-1"
        ).on("click", self.export):
            ui.icon("upload").classes("text-sm")
            ui.label("Export")

    def preview(self):
        cv = state.cv()
        if not cv or cv.output_path is None:
            ui.notify("No output video to preview!", type="warning")
            self.render_actions.refresh()  # type: ignore
            return
        with ui.dialog() as dialog, ui.card().classes(
            "w-72 bg-slate-900 border border-slate-700 p-4 gap-3"
        ):
            with ui.row(align_items="center").classes("justify-between w-full"):
                ui.label("Preview Output Video").classes(
                    "text-base font-semibold text-white"
                )
                ui.icon("close").classes(
                    "text-xl text-white hover:bg-blue-500 rounded-md cursor-pointer"
                ).on("click", dialog.close)
            with ui.element("div").classes(
                "w-full flex-1 min-h-0 overflow-hidden flex items-center justify-center bg-black p-2"
            ):
                self.video = ui.video(
                    to_url_path(cv.output_path),
                    controls=True,
                    muted=False,
                    autoplay=True,
                    loop=False,
                ).classes("video-prev w-full h-full object-contain")
        dialog.open()

    async def export(self):
        cv = state.cv()
        if not cv or cv.transcribe is None:
            ui.notify("No transcription available to export", type="warning")
            return
        with ui.dialog().props("persistent") as dialog, ui.card().classes(
            "w-80 bg-slate-900 border border-slate-700 p-4 gap-3"
        ):
            ui.label("Exporting Video").classes("text-base font-semibold text-white")
            step_label = ui.label("Preparing...").classes("text-xs text-slate-400")
            ui.linear_progress(show_value=False, color="sky-500").props("indeterminate")

        dialog.open()
        client = context.client

        def handle_event(args: EventArgs[str]):
            with client:
                step_label.set_text(args.step)

        try:
            final_video = await run.io_bound(export, cv, handle_event)
            state.videos[cv.key].output_path = str(final_video)
            save_generated(state.videos[cv.key].to_dict())
            dialog.close()
            ui.notify(f"Exported: {str(final_video)}", type="positive")
        except Exception as exc:
            dialog.close()
            ui.notify(f"Export failed: {exc}", type="negative")
        finally:
            self.render_actions.refresh()  # type: ignore


@ui.refreshable
def actions_row():
    ActionsRow()


def refresh():
    actions_row.refresh()
