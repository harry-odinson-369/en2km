from nicegui import ui


class ActionsRow(ui.row):

    def __init__(self):
        super().__init__(align_items="end")
        self.classes("justify-end overflow-y-hidden")

        with self:
            with ui.row(align_items="center").classes(
                "hover:bg-blue-500 duration-300 rounded-md px-2 cursor-pointer justify-center gap-1"
            ):
                ui.icon("upload").classes("text-sm")
                ui.label("Export").classes("text-md")


@ui.refreshable
def actions_row():
    ActionsRow()


def refresh():
    actions_row.refresh()
