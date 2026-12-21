from nicegui import ui
from collections.abc import Callable
from typing import Any

type ElementCallable = Callable[[], Any] | None


class Layout(ui.splitter):

    def __init__(
        self,
        videos: ElementCallable = None,
        transcribes: ElementCallable = None,
        texts: ElementCallable = None,
        audios: ElementCallable = None,
        video: ElementCallable = None,
        actions: ElementCallable = None,
    ):
        super().__init__(value=15)
        self.classes("w-full h-screen bg-[#111827]")

        with self.before:
            if videos:
                self.videos = videos()

        with self.after:
            with ui.splitter(value=15) as spl:
                spl.classes("w-full h-full")

                with spl.before:
                    if transcribes:
                        self.transcribes = transcribes()

                with spl.after:
                    with ui.splitter(value=70) as spl2:
                        spl2.classes("w-full h-full")
                        with spl2.before:
                            with ui.splitter(value=50, horizontal=True) as spl1:
                                spl1.classes("w-full h-full")

                                with spl1.before:
                                    if texts:
                                        self.texts = texts()

                                with spl1.after:
                                    if audios:
                                        self.audios = audios()

                        with spl2.after:
                            with ui.splitter(
                                horizontal=True,
                                value=56,
                                reverse=True,
                                limits=(56, 1024),
                            ) as spl3:
                                spl3.props('unit="px"')
                                spl3.classes("w-full h-full overflow-hidden")

                                with spl3.before:
                                    if video:
                                        self.video = video()

                                with spl3.after:
                                    with ui.column(align_items="center").classes(
                                        "w-full h-full items-center justify-start"
                                    ):
                                        if actions:
                                            self.actions = actions()
