from src.utils.setup import setup

setup()

from nicegui import ui
import sys

@ui.page("/")
def index() -> None:
    ui.label("Hello World! frm")


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="DUB Studio",
        reload=not getattr(sys, "frozen", False),
    )
