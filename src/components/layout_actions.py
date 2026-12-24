from nicegui import ui

class ActionsRow(ui.row):

    def __init__(self):
        super().__init__(align_items='center')
        self.classes('h-14 w-full justify-between overflow-y-hidden')

        with self:
            ...

@ui.refreshable
def actions_row():
    ActionsRow()

def refresh():
    actions_row.refresh()