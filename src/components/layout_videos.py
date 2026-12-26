from nicegui import ui, run
from pathlib import Path
from src.utils.file import pick
import src.core.state as state
from src.models.video import Video
from src.components.widget_video import VideoRow
import src.components.layout as lo
import src.services.gen as gen
from src.utils.utils import to_key
from src.services.gen import EventArgs
from collections.abc import Callable
from typing import Any

refresh_list: Callable[[], object] | None = None
generate_transcribe: Callable[[Video], Any] | None = None


def trigger_refresh_list() -> None:
    if refresh_list is not None:
        refresh_list()


async def trigger_generate_transcribe(video: Video):
    if generate_transcribe:
        await generate_transcribe(video)


class Videos(ui.element):
    def __init__(self) -> None:
        super().__init__(tag="div")

        self._rows: dict[str, VideoRow] = {}

        global refresh_list
        refresh_list = self.render_list.refresh
        global generate_transcribe
        generate_transcribe = self.generate

        self.classes(
            "p-0 m-0 gap-0 leading-none w-full h-full flex flex-col min-h-0 overflow-hidden bg-slate-800"
        )

        with self:
            with ui.row(align_items="center", wrap=False).classes(
                "w-full justify-between p-2 shrink-0"
            ):
                ui.label("Videos").classes("font-bold")
                ui.icon("add").classes(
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
            with ui.column().classes("w-full items-center gap-1 my-auto px-2 pb-24"):
                ui.link(
                    "Import Videos",
                ).classes(
                    "hover:bg-blue-500 hover:text-white text-blue-400 px-3 py-1.5 duration-300 rounded-md no-underline"
                ).on("click", self.pick_video)
            return

        with ui.column().classes("w-full min-w-0 gap-1 p-1 overflow-x-hidden"):
            for idx, item in enumerate(state.videos.items()):
                video = item[1]
                isdone = True if video.transcribe is not None else None
                row = VideoRow(
                    path=Path(video.path),
                    index=idx,
                    done=isdone == True,
                    generating=video.event is not None
                    and video.event.state == "progress",
                    on_click=lambda k=video: self.select(k),
                    on_generate=lambda k=video: self.generate(
                        k, cache=False if isdone == True else None
                    ),
                    on_copy_path=lambda k=video: ui.clipboard.write(k.path),
                    on_remove=lambda k=video: self.remove(k),
                )

                current = state.cv()
                if current is not None and current.key == video.key:
                    row.classes(add="is-selected")
                self._rows[video.key] = row

    async def generate(
        self,
        video: Video,
        cache: bool | None = None,
        no_select: bool | None = None,
        no_refresh: bool | None = None,
        no_error: bool | None = None,
    ):
        if no_select != True:
            self.select(video)

        if cache == False:
            # regenerate call
            state.videos[video.key] = Video(key=video.key, path=video.path)

        def _cb(e: EventArgs[Video]):
            if video.key in state.videos:
                state.videos[video.key].event = e
                if e.state == "done" and e.data is not None:
                    if isinstance(e.data, dict):
                        state.videos[video.key] = Video.parse(e.data)
                    else:
                        state.videos[video.key] = e.data
                    cv = state.cv()
                    if cv and cv.key == video.key:
                        if state.ct() is None and cv.transcribe:
                            state.current_transcribe = cv.transcribe[0]

            if no_refresh != True:
                lo.trigger_refresh_ui()
            self.render_list.refresh()

        await run.io_bound(
            gen.generate,
            video.path,
            event=_cb,
            cache=cache,
            no_error=no_error,
        )
        return

    def select(self, video: Video) -> None:
        state.current_video = video
        if video.transcribe:
            state.current_transcribe = video.transcribe[0]
        for key, row in self._rows.items():
            if key == video.key:
                row.classes(add="is-selected")
            else:
                row.classes(remove="is-selected")
        lo.trigger_refresh_ui()

    def remove(self, video: Video) -> None:
        ct = state.ct()
        if ct is not None and ct.video_key == video.key:
            state.current_transcribe = None
        cv = state.cv()
        if cv is not None and video.key == cv.key:
            state.current_video = None
        if cv:
            state.videos.pop(video.key)
        row = self._rows.pop(video.key, None)
        if row is not None:
            row.delete()
        next_key = next(iter(self._rows), None)
        if next_key in state.videos:
            self.select(state.videos[next_key])
        lo.trigger_refresh_ui()

        if len(state.videos) == 0:
            self.render_list.refresh()

    async def add_videos(self, paths: list[str] | tuple[str, ...]) -> None:
        videos = [(to_key(p), Video(key=to_key(p), path=p)) for p in paths]
        state.videos.update(videos)
        self.render_list.refresh()

        for i, v in enumerate(state.videos.items()):
            if v[1].transcribe is None:
                await self.generate(v[1], True, True, True, True)
                if i == 0:
                    if state.cv() is None:
                        for idx, v in enumerate(state.videos.items()):
                            if idx == 0:
                                self.select(v[1])
                                break

    async def pick_video(self) -> None:
        selected = await pick(
            title="Video Selection", allowed_ext=[".mp4", ".MP4"]
        )
        if not selected:
            return
        await self.add_videos([p for p in selected])


@ui.refreshable
def videos_ui() -> None:
    Videos()


def refresh():
    videos_ui.refresh()
