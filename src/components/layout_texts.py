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

refresh_text: Callable[[], Any] | None = None


def trigger_refresh_text() -> None:
    if refresh_text is not None:
        refresh_text()


class TextPreview(ui.element):

    default_text_input_classes = "w-full fit-textarea bg-black/50 text-white border border-slate-700/70 rounded-lg"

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
                        self.english_text_input = (
                            ui.textarea(
                                value=tran.text,
                                on_change=lambda e: self.on_english_change(
                                    e.value, tran
                                ),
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
                    with ui.row(align_items="center").classes("mb-2"):
                        ui.label("Khmer").classes("font-bold leading-tight shrink-0")
                        self.render_gen_btn()

                    if tran is not None:
                        self.khmer_text_input = (
                            ui.textarea(
                                value=tran.target,
                                on_change=lambda e: self.on_khmer_change(e.value, tran),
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
    def render_gen_btn(self):
        ct = state.ct()
        if ct and gen.is_generating_all_trans == False:
            if ct.event and ct.event.state != "done":
                return
            else:
                with ui.element("div").on("click", lambda: self.generate(ct)).classes(
                    "hover:bg-blue-500 hover:text-white text-blue-400 px-2 py-[1px] cursor-pointer duration-300 rounded-md"
                ):
                    ui.label("Generate")

    @async_debounce(1)
    def on_english_change(self, e: str, tran: Transcribe):
        if len(e) == 0:
            return
        tran.text = e
        self.english_text_input.update()
        save_generated(state.videos[tran.video_key].to_dict())

    @async_debounce(1)
    def on_khmer_change(self, e: str, tran: Transcribe):
        if len(e) == 0:
            return
        tran.target = e
        self.khmer_text_input.update()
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
                    save_generated(video.to_dict())
                ct = state.ct()
                if ct and ct.index == tran.index:
                    ap.trigger_refresh_khmer_audio_ui()
                    self.render_gen_btn.refresh()
                ts.trigger_refresh_list()

        asyncio.create_task(run.io_bound(gen.generate_khmer_audio, tran, _cb))


@ui.refreshable
def text_preview_ui():
    TextPreview()


def refresh():
    text_preview_ui.refresh()
