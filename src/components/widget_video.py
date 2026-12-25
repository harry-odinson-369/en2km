from nicegui import ui
from pathlib import Path
from collections.abc import Callable
from typing import Optional, Any

type ClickCallback = Optional[Callable[[], Any]]


class VideoRow(ui.row):

    def __init__(
        self,
        path: Path,
        index: int,
        done: bool = False,
        generating: bool = False,
        on_click: ClickCallback = None,
        on_generate: ClickCallback = None,
        on_copy_path: ClickCallback = None,
        on_remove: ClickCallback = None,
    ):
        super().__init__(align_items="center", wrap=False)
        self.path = path
        self.on_click = on_click
        self.on_generate = on_generate
        self.on_copy_path = on_copy_path
        self.on_remove = on_remove
        self.classes(
            "video-row w-full min-w-0 overflow-hidden justify-start gap-2 p-2 "
            "rounded-md duration-300 cursor-pointer"
        )
        if self.on_click:
            self.on("click", self.on_click)
        with self:
            if generating == True:
                ui.spinner(color="white", thickness=8)
            else:
                ui.icon("videocam").classes("text-lg shrink-0")
            ui.label(f"{index}. {path.name}").classes(
                "text-sm select-none flex-1 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis"
            )

            with ui.context_menu():
                if self.on_generate and generating == False:
                    ui.menu_item(
                        "Generate" if done == False else "Regenerate",
                        on_click=self.on_generate,
                    )
                if self.on_copy_path:
                    ui.menu_item("Copy path", on_click=self.on_copy_path)
                ui.separator()
                if self.on_remove and generating == False:
                    ui.menu_item("Remove", on_click=self.on_remove).classes(
                        "text-red-400"
                    )
