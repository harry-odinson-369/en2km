from tkinter import filedialog
import tkinter as tk
from src.utils.utils import is_local_host
from src.services.picker import ClientFilesPicker
from nicegui import run
import src.core.state as state


def _native_pick(
    title: str | None = None, filetypes: list[tuple[str, str]] | None = None
):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return filedialog.askopenfilenames(
            title=title or "File Selection",
            filetypes=filetypes or [("All files", "*.*")],
        )
    finally:
        root.destroy()


async def pick(
    title: str | None = None, allowed_ext: list[str] | None = None
) -> list[str]:
    is_local = await is_local_host()

    if is_local == True:
        results = await run.io_bound(
            _native_pick,
            title,
            [("Files", " ".join([f"*{n}" for n in (allowed_ext or [".*"])]))],
        )
        if not results:
            return []
        files = []
        for s in results:
            files.append(s)
        return files
    else:
        picker = ClientFilesPicker(
            start_dir=state.working_dir,
            hide_hidden=True,
            allowed_ext=tuple(allowed_ext or []),
            ignore_dirs={"_output", ".output", "_temp", ".temp"},
        )
        files = await picker
        return files or []
