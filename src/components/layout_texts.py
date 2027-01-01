from nicegui import ui, run
from collections.abc import Callable
import src.core.state as state
from src.utils.utils import save_generated, async_debounce
from src.models.transcribe import Transcribe
import asyncio
from src.models.event import EventArgs
import src.components.layout_audios as ap
import src.components.layout_transcribes as ts
import src.services.gen as gen
from typing import Any
from src.services.align import auto_create_regions

refresh_text: Callable[[], Any] | None = None


def trigger_refresh_text() -> None:
    if refresh_text is not None:
        refresh_text()


class TextPreview(ui.element):

    default_text_input_classes = "w-full fit-textarea bg-black/50 text-white border border-slate-700/70 rounded-lg"

    def __init__(self):
        super().__init__()

        global refresh_text
        refresh_text = self.render_text.refresh # type: ignore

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
                        self.english_text_input = (
                            ui.textarea(
                                value=tran.text,
                                on_change=lambda e: self.on_en_change(e.value, tran),  # type: ignore
                            )
                            .props("borderless outlined")
                            .classes(self.default_text_input_classes)
                        )
                    else:
                        with ui.row(align_items="center").classes(
                            "w-full justify-center my-auto pb-6"
                        ):
                            ui.label("No selected transcribe").classes(
                                "text-sm text-gray-400 m-0 p-0"
                            )
            with spl2.after:
                with ui.column().classes("w-full h-full gap-0 p-2 flex-nowrap"):
                    with ui.row(align_items="center").classes(
                        "mb-2 justify-between w-full"
                    ):
                        with ui.row(align_items="center"):
                            ui.label("Khmer").classes(
                                "font-bold leading-tight shrink-0"
                            )
                            self.render_generate_btn()
                        self.render_ultimate_button()

                    if tran is not None:
                        self.khmer_text_input = (
                            ui.textarea(
                                value=tran.target,
                                on_change=lambda e: self.on_km_change(e.value, tran),  # type: ignore
                            )
                            .props("borderless outlined")
                            .classes(self.default_text_input_classes)
                        )
                    else:
                        with ui.row(align_items="center").classes(
                            "w-full justify-center my-auto pb-6"
                        ):
                            ui.label("No selected transcribe").classes(
                                "text-sm text-gray-400 m-0 p-0"
                            )

    @ui.refreshable_method
    def render_generate_btn(self):
        ct = state.ct()
        if ct:
            has_target = len(ct.target.strip().replace(" ", "")) != 0
            if gen.is_generating_all_trans == True:
                return
            elif has_target and ct.event and ct.event.state != "done":
                with ui.row(align_items="center").classes("gap-1 p-0"):
                    ui.spinner(color="white", thickness=8)
                    ui.label("Generating").classes("text-gray-400")
            elif not has_target:
                return
            else:
                with ui.element("div").on("click", lambda: self.generate(ct)).classes(
                    "hover:bg-blue-500 hover:text-white text-blue-300 px-2 cursor-pointer duration-300 rounded-md"
                ):
                    ui.label("Generate")

    @ui.refreshable_method
    def render_ultimate_button(self):
        ct = state.ct()
        if ct:
            with ui.row(align_items="center").classes("gap-1"):
                self.ultimate_switch = (
                    ui.checkbox(
                        value=ct.ultimate_clone,
                        on_change=lambda e: self.on_ultimate_change(ct, e.value == True),  # type: ignore
                    )
                    .props("dense size=sm")
                    .classes("m-0 p-0 w-auto shrink-1")
                )
                ui.label("Ultimate Clone").classes("text-white/80")

    @async_debounce(0.5)
    def on_ultimate_change(self, ct: Transcribe, v: bool):
        ct.ultimate_clone = v
        self.render_ultimate_button.refresh()
        save_generated(state.videos[ct.video_key].to_dict())

    @async_debounce(0.5)
    def on_en_change(self, e: str, tran: Transcribe):
        tran.text = e
        self.english_text_input.update()
        save_generated(state.videos[tran.video_key].to_dict())

    @async_debounce(0.5)
    def on_km_change(self, e: str, tran: Transcribe):
        tran.target = e
        self.khmer_text_input.update()
        self.render_generate_btn.refresh()
        ts.trigger_refresh_list()
        save_generated(state.videos[tran.video_key].to_dict())

    async def generate(self, tran: Transcribe):

        def _cb(e: EventArgs[str]):
            video = state.videos[tran.video_key]
            trans = video.transcribe
            if trans:
                trans[tran.index].event = e
                trans[tran.index].res_wav_path = None
                if e.state == "done":
                    trans[tran.index].res_wav_path = e.data
                    trans[tran.index].regions = auto_create_regions(trans[tran.index])
                    save_generated(video.to_dict())
                ct = state.ct()
                if ct and ct.index == tran.index:
                    ap.trigger_refresh_khmer_audio_ui()
                    self.render_generate_btn.refresh()
                ts.trigger_refresh_list()

        asyncio.create_task(run.io_bound(gen.generate_khmer_audio, tran, _cb))


@ui.refreshable
def text_preview_ui():
    TextPreview()


def refresh():
    text_preview_ui.refresh()
