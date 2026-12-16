from tkinter import filedialog
import tkinter as tk
from typing import Literal
from nicegui import run


def _pick(title: str | None = None, filetypes: list[tuple[str, str]] | None = None):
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
    title: str | None = None, filetypes: list[tuple[str, str]] | None = None
) -> list[str]:
    results = await run.io_bound(_pick, title, filetypes)
    if not results:
        return []
    files = []
    for s in results:
        files.append(s)
    return files
