from nicegui import ui
from pathlib import Path


class ClientFilesPicker(ui.dialog):

    def __init__(
        self,
        start_dir: str = ".",
        allowed_ext: tuple[str, ...] = (),
        allowed_dirs: tuple[str, ...] | set[str] = (),
        ignore_dirs: tuple[str, ...] | set[str] = (),
        hide_hidden: bool = True,
    ) -> None:
        super().__init__()

        self.root_dir = Path(start_dir).resolve()
        self.current_dir = self.root_dir
        self.allowed_ext = tuple(ext.lower() for ext in allowed_ext)

        # Store allowed and ignored names in lowercase for case-insensitive matching
        self.allowed_dirs = {name.lower() for name in allowed_dirs}
        self.ignore_dirs = {name.lower() for name in ignore_dirs}

        self.hide_hidden = hide_hidden
        self.selected_paths: set[Path] = set()
        self.row_elements: dict[Path, ui.row] = {}

        with self, ui.card().classes("w-1/2 max-w-full h-3/4 bg-slate-800"):
            ui.label("Select Files").classes("text-lg font-bold")
            self.path_label = ui.label().classes("text-xs text-gray-400 break-all")

            with ui.row().classes("w-full justify-between items-center"):
                self.count_label = ui.label("0 files selected").classes(
                    "text-sm font-medium text-blue-400"
                )
                with ui.row().classes("gap-1"):
                    ui.button("Select All", on_click=self.select_all_in_dir).props(
                        "flat dense size=sm text-color=blue-400"
                    ).classes("px-1")
                    ui.button("Clear", on_click=self.clear_selection).props(
                        "flat dense size=sm text-color=gray-400"
                    ).classes("px-1")

            self.list_container = ui.column().classes(
                "w-full h-full overflow-y-auto border rounded p-2 gap-1"
            )

            with ui.row().classes("w-full justify-end mt-2 gap-2"):
                ui.button("Cancel", on_click=lambda: self.submit([])).props("flat")
                self.confirm_btn = ui.button(
                    "Confirm (0)",
                    icon="check",
                    on_click=lambda: self.submit(
                        [str(p) for p in sorted(self.selected_paths)]
                    ),
                )
                self.confirm_btn.disable()

        self.refresh_list()

    def is_visible_dir(self, folder: Path) -> bool:
        name_lower = folder.name.lower()
        if self.hide_hidden and name_lower.startswith("."):
            return False
        if name_lower in self.ignore_dirs:
            return False
        if self.allowed_dirs and name_lower not in self.allowed_dirs:
            return False
        return True

    def refresh_list(self) -> None:
        self.path_label.set_text(str(self.current_dir))
        self.list_container.clear()
        self.row_elements.clear()

        with self.list_container:
            if (
                self.current_dir != self.root_dir
                and self.current_dir.parent != self.current_dir
            ):
                ui.button(
                    ".. (Parent Folder)",
                    icon="arrow_upward",
                    on_click=lambda: self.navigate(self.current_dir.parent),
                ).props("flat align=left").classes("w-full text-amber-700")

            try:
                items = sorted(
                    self.current_dir.iterdir(),
                    key=lambda p: (not p.is_dir(), p.name.lower()),
                )
            except PermissionError:
                ui.label("Permission denied").classes("text-red-500")
                return

            for item in items:
                if item.is_dir():
                    if not self.is_visible_dir(item):  # <-- CHANGE THIS LINE
                        continue
                    ui.button(
                        item.name,
                        icon="folder",
                        on_click=lambda _, p=item: self.navigate(p),
                    ).props("flat align=left text-color=gray-200").classes("w-full")

                elif not self.allowed_ext or item.suffix.lower() in self.allowed_ext:
                    is_selected = item in self.selected_paths
                    bg_class = (
                        "bg-blue-500 text-white"
                        if is_selected
                        else "hover:bg-gray-300 hover:text-gray-800 text-gray-200"
                    )

                    row = ui.row().classes(
                        f"w-full items-center px-3 py-1.5 rounded cursor-pointer select-none transition-colors {bg_class}"
                    )
                    row.on("click", lambda _, p=item: self.toggle_file(p))
                    with row:
                        ui.icon("description").classes("text-base")
                        ui.label(item.name).classes("text-sm truncate flex-1")

                    self.row_elements[item] = row

    def update_status(self) -> None:
        count = len(self.selected_paths)
        self.count_label.set_text(f'{count} file{"s" if count != 1 else ""} selected')
        self.confirm_btn.set_text(f"Confirm ({count})")
        self.confirm_btn.enable() if count > 0 else self.confirm_btn.disable()

    def toggle_file(self, path: Path) -> None:
        row = self.row_elements.get(path)
        if path in self.selected_paths:
            self.selected_paths.remove(path)
            if row:
                row.classes(
                    remove="bg-blue-500 text-white",
                    add="hover:bg-gray-300 hover:text-gray-800 text-gray-200",
                )
        else:
            self.selected_paths.add(path)
            if row:
                row.classes(
                    remove="hover:bg-gray-300 hover:text-gray-800 text-gray-200",
                    add="bg-blue-500 text-white",
                )
        self.update_status()

    def select_all_in_dir(self) -> None:
        for path in list(self.row_elements.keys()):
            if path not in self.selected_paths:
                self.toggle_file(path)

    def clear_selection(self) -> None:
        for path in list(self.selected_paths):
            if path in self.row_elements:
                self.toggle_file(path)
        self.selected_paths.clear()
        self.update_status()

    def navigate(self, new_dir: Path) -> None:
        resolved = new_dir.resolve()
        if not resolved.is_relative_to(self.root_dir):
            return
        self.current_dir = resolved
        self.refresh_list()
