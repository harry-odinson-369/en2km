from nicegui import ui, run
from pathlib import Path
from src.utils.file import pick
import src.core.state as state
from src.core.models import Video
from src.components.video_row import VideoRow
import src.components.transcribe as ts
import src.services.gen as gen
from src.utils.utils import to_key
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
        if len(state.videos) == 0:
            with ui.column().classes("w-full items-center gap-1 mt-12 p-2"):
                ui.label("No videos selected").classes("text-sm text-gray-500 m-0 p-0")
                ui.link(
                    "Import Videos",
                ).classes(
                    "hover:bg-blue-500 hover:text-white px-3 py-1.5 duration-300 rounded-md no-underline"
                ).on("click", self.pick_video)
            return

        with ui.column().classes("w-full min-w-0 gap-1 p-1 overflow-x-hidden"):
            for idx, item in enumerate(state.videos.items()):
                video = item[1]
                row = VideoRow(
                    path=Path(video.path),
                    index=idx,
                    on_click=lambda k=video: self.select(k),
                    on_generate=lambda k=video: self.generate(k),
                    on_copy_path=lambda k=video: ui.clipboard.write(k.path),
                    on_remove=lambda k=video: self.remove(k),
                )

                current = state.get_current_video()
                if current.key == video.key:
                    row.classes(add="is-selected")
                self._rows[video.key] = row

    def generate(self, video: Video):
        self.select(video)

        def _cb(e: EventArgs):

            if video.key in state.videos:
                state.videos[video.key].event = e

            ts.trigger_refresh_list()

        asyncio.create_task(run.io_bound(gen.generate, video.path, event=_cb))
        return

    def select(self, video: Video) -> None:
        prev = state.get_current_video()
        if prev.key == video.key:
            return
        state.current_video = video
        for key, row in self._rows.items():
            if key == video.key:
                row.classes(add="is-selected")
            else:
                row.classes(remove="is-selected")
        ts.trigger_refresh_list()

    def remove(self, video: Video) -> None:
        if video.key == state.get_current_video().key:
            state.current_video = None
        state.videos.pop(video.key)
        row = self._rows.pop(video.key, None)
        if row is not None:
            row.delete()
        next_key = next(iter(self._rows), None)
        if next_key in state.videos:
            self.select(state.videos[next_key])
        ts.trigger_refresh_list()

        if len(state.videos) == 0:
            self.render_list.refresh()

    def add_videos(self, paths: list[str] | tuple[str, ...]) -> None:
        state.videos.update(
            [(to_key(p), Video(key=to_key(p), path=p)) for p in paths]
        )
        self.render_list.refresh()

    async def pick_video(self) -> None:
        selected = await pick(
            title="Video Selection", filetypes=[("Video files", "*.mp4 *.MP4")]
        )
        if not selected:
            return
        self.add_videos([p for p in selected])


@ui.refreshable
def videos_ui() -> None:
    Videos()
