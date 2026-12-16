from nicegui import ui
from collections.abc import Callable
from typing import Any

type ElementCallable = Callable[[], Any] | None


class Layout(ui.splitter):

    def __init__(
        self, videos: ElementCallable = None, transcribe: ElementCallable = None
    ):
        super().__init__(value=15)
        self.classes("w-full h-screen")

        with self.before:
            if videos:
                self.videos_comp = videos()

        with self.after:
            with ui.splitter(value=25) as spl:
                spl.classes("w-full h-full")

                with spl.before:
                    if transcribe:
                        self.transcribe_comp = transcribe()

                with ui.splitter(value=50, horizontal=True) as spl1:
                    spl1.classes("w-full h-full")

                    with spl1.before:
                        with ui.splitter(value=50, horizontal=True) as spl2:
                            spl2.classes("w-full h-full")

                            with spl2.before:
                                ui.label("English").classes("p-2 font-bold")

                            with spl2.after:
                                ui.label("Khmer").classes("p-2 font-bold")

                    with spl1.after:
                        ui.label("Audio Preview").classes("p-2 font-bold")
