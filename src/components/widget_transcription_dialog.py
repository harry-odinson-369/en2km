from nicegui import ui
import src.core.state as state
from src.utils.utils import save_generated, is_local_host, is_valid_json
import src.services.tsl as tsl
from src.models.transcribe import Transcribe


class TranscriptionDialog(ui.dialog):

    def __init__(self):
        super().__init__()
        self.__is_translating = False
        cv = state.cv()
        if cv and cv.transcribe:
            self.raw = tsl.get_raw_transcribe_format(cv.transcribe)
        with (
            self,
            ui.card()
            .style("width: 90vw; max-width: 1100px; height: 85vh;")
            .classes(
                "flex flex-col flex-nowrap gap-2 p-4 bg-gray-900 text-white overflow-hidden"
            ),
        ):
            with ui.row(align_items="center").classes("gap-3"):
                ui.label("Transcription").classes("font-bold text-base shrink-0")
                self.render_tsl_btn()
            self.render_editable_box()

    @ui.refreshable_method
    def render_tsl_btn(self):
        # if self.__is_translating:
        #     ui.spinner(thickness=7).classes("text-white")
        # else:
        #     ui.label("AI Translate").classes(
        #         "text-blue-300 hover:bg-blue-500 rounded-md px-3 py-[1px] duration-300 cursor-pointer hover:text-white"
        #     ).on("click", self.translate)
        ui.label("Copy AI Prompt").classes(
            "text-green-300 hover:bg-blue-500 rounded-md px-3 py-[1px] duration-300 cursor-pointer hover:text-white"
        ).on("click", self.copy_prompt)

    def translate(self):
        self.__is_translating = True
        self.render_tsl_btn.refresh()


    async def copy_prompt(self):
        is_local = await is_local_host()
        if is_local:
            ui.clipboard.write(tsl.get_prompt(self.raw))
        else:
            await ui.run_javascript(
                f"navigator.clipboard.writeText(`{tsl.get_prompt(self.raw)}`)"
            )
        ui.notify("Copied to clipboard!")

    @ui.refreshable_method
    def render_editable_box(self):
        box = (
            ui.textarea()
            .bind_value(self, "raw")
            .props("dark outlined dense hide-bottom-space autofocus")
            .classes("w-full fit-textarea bg-black/70")
        )
        with ui.row().classes("w-full justify-end gap-2 shrink-0"):

            def save():
                val = box.value
                if is_valid_json(val) == False:
                    ui.notify("Invalid json format!", color="red-500")
                    return
                self.submit(val)

            def cancel():
                self.submit(None)

            ui.button("Cancel", on_click=cancel).props("flat").classes("text-blue-300")
            ui.button("Save", on_click=save, color="blue-500")
