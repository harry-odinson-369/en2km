from nicegui import ui, context, run
from src.utils.video import export
import src.core.state as state
from src.models.event import EventArgs


class ActionsRow(ui.row):

    def __init__(self):
        super().__init__(align_items="end")
        self.classes("justify-end overflow-y-hidden")

        with self:
            with ui.row(align_items="center").classes(
                "hover:bg-blue-500 duration-300 rounded-md px-2 cursor-pointer justify-center gap-1"
            ).on("click", self.export):
                ui.icon("upload").classes("text-sm")
                ui.label("Export").classes("text-md")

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
            dialog.close()
            ui.notify(f"Exported: {str(final_video)}", type="positive")
        except Exception as exc:
            dialog.close()
            ui.notify(f"Export failed: {exc}", type="negative")


@ui.refreshable
def actions_row():
    ActionsRow()


def refresh():
    actions_row.refresh()
