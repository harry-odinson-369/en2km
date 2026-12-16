from nicegui import ui


def load_css():
    ui.add_css("""
        .video-row:hover {
            background-color: #9ca3af;
            color: #ffffff;
        }
        .video-row.is-selected,
        .video-row.is-selected:hover {
            background-color: #3b82f6;
            color: #ffffff;
        }
    """)
