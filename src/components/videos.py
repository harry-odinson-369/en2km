from nicegui import ui, run
from pathlib import Path
from src.utils.file import pick
import src.core.state as state
from src.components.video_row import VideoRow
import src.components.transcribe as ts
import src.services.gen as gen
from src.services.gen import EventArgs
import asyncio
from collections.abc import Callable

refresh_list: Callable[[], object] | None = None


def trigger_refresh_list() -> None:
    if refresh_list is not None:
        refresh_list()


class Videos(ui.element):
    def __init__(self) -> None:
        super().__init__(tag="div")

        self._rows: dict[str, VideoRow] = {}

        global refresh_list
        refresh_list = self.render_list.refresh

        self.classes(
            "p-0 m-0 gap-0 leading-none w-full h-full flex flex-col min-h-0 overflow-hidden"
        )

        with self:
            with ui.row(align_items="center", wrap=False).classes(
                "w-full justify-between p-2 shrink-0"
            ):
                ui.label("Videos").classes("font-bold")
                ui.icon("add_circle").classes(
                    "text-xl hover:bg-blue-500 hover:text-white duration-300 rounded-md cursor-pointer"
                ).on("click", self.pick_video)

            with ui.scroll_area().props(
                'content-style="width: 100%; max-width: 100%; padding: 0;"'
            ).classes("w-full flex-1 min-h-0 p-0 overflow-x-hidden"):
                self.render_list()

    @ui.refreshable_method
    def render_list(self) -> None:
        self._rows.clear()
        if not state.VIDEOS:
            with ui.column().classes("w-full items-center gap-1 mt-12 p-2"):
                ui.label("No videos selected").classes("text-sm text-gray-500 m-0 p-0")
                ui.link(
                    "Import Videos",
                ).classes(
                    "hover:bg-blue-500 hover:text-white px-3 py-1.5 duration-300 rounded-md no-underline"
                ).on("click", self.pick_video)
            return

        with ui.column().classes("w-full min-w-0 gap-1 p-1 overflow-x-hidden"):
            for idx, path in enumerate(state.VIDEOS):
                key = str(path)
                row = VideoRow(
                    path=path,
                    index=idx,
                    on_click=lambda k=key: self.select(k),
                    on_generate=lambda k=key: self.generate(k),
                    on_copy_path=lambda k=key: ui.clipboard.write(k),
                    on_remove=lambda k=key: self.remove(k),
                )
                if state.STRUCT.get("file") == key:
                    row.classes(add="is-selected")
                self._rows[key] = row

    def generate(self, key: str | None):
        if key is None:
            return
        self.select(key)

        def _cb(e: EventArgs):
            print(e.step)

        # TODO: finish this task
        task = asyncio.create_task(run.io_bound(gen.generate, key, event=_cb))
        return

    def select(self, key: str | None) -> None:
        prev = state.STRUCT.get("file")
        if prev == key:
            return
        if prev in self._rows:
            self._rows[prev].classes(remove="is-selected")
        state.STRUCT["file"] = key
        if key in self._rows:
            self._rows[key].classes(add="is-selected")
        ts.trigger_refresh_list()

    def remove(self, key: str) -> None:
        state.VIDEOS.remove(Path(key))
        row = self._rows.pop(key, None)
        if row is not None:
            row.delete()
        if state.STRUCT.get("file") == key:
            next_key = next(iter(self._rows), None)
            self.select(next_key)

        if len(state.VIDEOS) == 0:
            self.render_list.refresh()

    def add_videos(self, paths: list[Path] | tuple[Path, ...]) -> None:
        before = len(state.VIDEOS)
        state.VIDEOS.update(paths)
        if len(state.VIDEOS) != before:
            self.render_list.refresh()

    async def pick_video(self) -> None:
        selected = await pick(
            title="Video Selection", filetypes=[("Video files", "*.mp4 *.MP4")]
        )
        if not selected:
            return
        self.add_videos([Path(p) for p in selected])


@ui.refreshable
def videos_ui() -> None:
    Videos()
