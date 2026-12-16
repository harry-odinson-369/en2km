from nicegui import ui
from pathlib import Path
from collections.abc import Callable
from typing import Optional

type ClickCallback = Optional[Callable[[], None]]


class VideoRow(ui.row):

    def __init__(
        self,
        path: Path,
        index: int,
        on_click: ClickCallback = None,
        on_generate: ClickCallback = None,
        on_copy_path: ClickCallback = None,
        on_remove: ClickCallback = None,
    ):
        super().__init__(align_items="center", wrap=False)
        self.path = path
        self.classes(
            "video-row w-full min-w-0 overflow-hidden justify-start gap-2 p-2 "
            "hover:bg-gray-400 rounded-md hover:text-white duration-300 cursor-pointer"
        )
        if on_click:
            self.on("click", on_click)
        with self:
            ui.icon("videocam").classes("text-lg shrink-0")
            ui.label(f"{index}. {path.name}").classes(
                "text-sm select-none flex-1 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis"
            )

            with ui.context_menu():
                if on_generate:
                    ui.menu_item("Generate", on_click=on_generate)
                if on_copy_path:
                    ui.menu_item("Copy path", on_click=on_copy_path)
                ui.separator()
                if on_remove:
                    ui.menu_item("Remove", on_click=on_remove).classes("text-red-500")
