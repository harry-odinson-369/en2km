from nicegui import ui, run
import src.core.state as state
from collections.abc import Callable
from src.components.widget_transcribe import TranscribeRow
from pathlib import Path
from src.models.transcribe import Transcribe
import src.components.layout_texts as tp
import src.components.layout_audios as ap
import json
from typing import Any
from src.utils.utils import is_valid_json, save_generated
from src.services.tsl import TRANSLATION_PROMPT_TEXT
import asyncio
from src.models.event import EventArgs
import src.services.gen as gen
from src.utils.utils import set_ignore_pointer, confirm

refresh_list: Callable[[], object] | None = None
refresh_actions: Callable[[], object] | None = None


def trigger_refresh_list() -> None:
    if refresh_list is not None:
        refresh_list()
    if refresh_actions is not None:
        refresh_actions()


class Transcribes(ui.element):

    default_action_classes = "text-lg hover:bg-blue-500 hover:text-white duration-300 rounded-md cursor-pointer"

    def __init__(self):
        super().__init__(tag="div")

        self._rows: dict[int, TranscribeRow] = {}

        global refresh_list
        global refresh_actions
        refresh_list = self.render_list.refresh
        refresh_actions = self.render_actions.refresh

        self.classes(
            "p-0 m-0 gap-0 leading-none w-full h-full flex flex-col min-h-0 overflow-hidden"
        )

        with self:
            with ui.row(align_items="center", wrap=False).classes(
                "w-full justify-between p-2 shrink-0"
            ):
                ui.label("Transcribe").classes("font-bold")

                self.actions_row = ui.row(align_items="center")
                with self.actions_row:
                    self.render_actions()
                    ui.timer(
                        0.1,
                        lambda: set_ignore_pointer(
                            self.actions_row, gen.is_generating_all_trans
                        ),
                    )

            with (
                ui.scroll_area()
                .props('content-style="width: 100%; max-width: 100%; padding: 0;"')
                .classes("w-full flex-1 min-h-0 p-0 overflow-x-hidden")
            ):
                self.render_list()

    @ui.refreshable_method
    def render_actions(self):
        cv = state.cv()

        if cv is None:
            return

        if cv.transcribe is not None:
            ui.icon("restart_alt").classes(self.default_action_classes).tooltip(
                "Generate all khmer audio"
            ).on("click", self.generate_all)
            ui.icon("edit_note").classes(self.default_action_classes).tooltip(
                "Edit raw transcribe text"
            ).on("click", self.edit_raw_trans)

        return

    @ui.refreshable_method
    def render_list(self) -> None:
        self._rows.clear()
        video = state.cv()
        if video is None:
            with ui.column().classes("w-full items-center gap-1 my-auto px-2 pb-24"):
                ui.label("No selected video").classes("text-sm text-gray-400 m-0 p-0")
            return

        if video.transcribe is None and video.event is None:
            with ui.column().classes("w-full items-center gap-1 my-auto px-2 pb-24"):
                ui.label("No transcribe").classes("text-sm text-gray-400 m-0 p-0")

        if video.transcribe is None and video.event and video.event.state != "done":
            with ui.column().classes("w-full items-start gap-1 my-auto px-2 pb-24"):
                ui.linear_progress(show_value=False, color="blue-500").props(
                    "indeterminate"
                )
                ui.label(video.event.step).classes("text-sm text-gray-400 m-0 p-0")

        if video.transcribe:
            self.listview = ui.column().classes(
                "w-full min-w-0 gap-1 p-1 mt-[2px] overflow-x-hidden"
            )
            with self.listview:
                for _, item in enumerate(video.transcribe.items()):
                    tran = item[1]

                    on_gen: Callable[[], None] | None = None
                    generating = (
                        tran.event is not None and tran.event.state == "progress"
                    )

                    if (
                        gen.is_generating_all_trans == False
                        and len(tran.target) != 0
                        and generating == False
                    ):
                        on_gen = lambda t=tran: self.generate(t)

                    row = TranscribeRow(
                        path=Path(tran.ref_wav_path),
                        index=tran.index + 1,
                        done=tran.res_wav_path is not None,
                        generating=generating,
                        on_click=lambda t=tran: self.select(t),
                        on_generate=on_gen,
                    )

                    current = state.ct()
                    if current is not None and current.index == tran.index:
                        row.classes(add="is-selected")
                    self._rows[tran.index] = row

    async def generate_all(self):
        if await confirm("Are you want to generate all transcribe?"):
            cv = state.cv()
            if cv:
                if cv.transcribe:

                    def _cb(i: int, e: EventArgs[Transcribe]):
                        self.render_list.refresh()
                        ct = state.ct()
                        if ct and ct.index == i:
                            ap.trigger_refresh_khmer_audio_ui()
                        save_generated(cv.to_dict())

                    def _update():
                        set_ignore_pointer(
                            self.actions_row, gen.is_generating_all_trans
                        )
                        if cv.transcribe and state.ct() == None:
                            self.select(cv.transcribe[0])
                        self.render_list.refresh()
                        ap.trigger_refresh_khmer_audio_ui()
                        tp.trigger_refresh_text()

                    asyncio.create_task(
                        run.io_bound(
                            gen.generate_all_khmer_audio, cv.transcribe, _cb, _update
                        )
                    )

    def generate(self, tran: Transcribe, no_select: bool = False) -> None:
        if no_select != True:
            self.select(tran)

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
                    tp.trigger_refresh_text()
                self.render_list.refresh()

        asyncio.create_task(run.io_bound(gen.generate_khmer_audio, tran, _cb))

    def select(self, tran: Transcribe):
        prev = state.ct()
        if prev is not None and prev.index == tran.index:
            return
        state.current_transcribe = tran
        for idx, row in self._rows.items():
            if idx == tran.index:
                row.classes(add="is-selected")
            else:
                row.classes(remove="is-selected")
        tp.trigger_refresh_text()
        ap.refresh()

    async def edit_raw_trans(self) -> str | None:
        cv = state.cv()
        if cv is None:
            return
        if cv.transcribe is None:
            return
        with (
            ui.dialog() as dialog,
            ui.card()
            .style("width: 90vw; max-width: 1100px; height: 85vh;")
            .classes(
                "flex flex-col flex-nowrap gap-2 p-4 bg-gray-900 text-white overflow-hidden"
            ),
        ):
            ui.label("Transcription").classes("font-bold text-base shrink-0")
            dictionary: dict[int, dict[str, Any]] = {}
            for _, v in cv.transcribe.items():
                dictionary[v.index] = {
                    "key": v.video_key,
                    "text": v.text,
                    "target": v.target,
                }
            text = json.dumps(dictionary, ensure_ascii=False, indent=2)
            box = (
                ui.textarea(value=text)
                .props("dark outlined dense hide-bottom-space autofocus")
                .classes("w-full fit-textarea")
            )

            with ui.row().classes("w-full justify-end gap-2 shrink-0"):

                def copy_prompt():
                    ui.clipboard.write(TRANSLATION_PROMPT_TEXT + f'\n"{text}"')
                    ui.notify("Copied to clipboard!")

                def save():
                    val = box.value
                    if is_valid_json(val) == False:
                        ui.notify("Invalid json format!", color="red-500")
                        return
                    dialog.submit(val)

                ui.button("Cancel", on_click=lambda: dialog.submit(None)).props("flat")
                ui.button("Copy Prompt", on_click=copy_prompt, color="green-700")
                ui.button("Save", on_click=save, color="blue-600")

        res = await dialog
        if res is None:
            return
        trans: dict[str, Any] = json.loads(res)
        for k, v in trans.items():
            if isinstance(v, dict):
                key = v.get("key", None)
                if key is None:
                    continue
                if key in state.videos:
                    target = v.get("target", None)
                    if target:
                        cv.transcribe[int(k)].target = target

        tp.trigger_refresh_text()
        ap.trigger_refresh_ui()
        self.render_list.refresh()
        save_generated(cv.to_dict())


@ui.refreshable
def transcribe_ui() -> None:
    Transcribes()

def refresh():
    transcribe_ui.refresh()