from nicegui import ui
from src.models.transcribe import Transcribe
from src.components.widget_waveform import Waveform
from src.utils.utils import format_timecode, set_ignore_pointer


class AudioControls(ui.element):

    action_btn_classes = (
        " cursor-pointer hover:bg-blue-500 rounded-md duration-300 px-[3px]"
    )

    def __init__(
        self,
        transcribe: Transcribe,
        target: str = "ref_wav_path",
        label: str = "Audio",
        enabled: bool = True,
        video_class: str = ".video-prev",
    ):
        super().__init__("div")
        self.video_class = video_class
        self.transcribe = transcribe
        self.enabled: bool = enabled
        self.classes("w-full")
        self.switch: ui.checkbox | None = None
        self.waveform: Waveform | None = None

        with self:
            with ui.row(align_items="center").classes("gap-0 pb-2"):
                self.switch = (
                    ui.checkbox(
                        value=self.enabled,
                        on_change=lambda e: self.on_toggle_enable(e.value or False),
                    )
                    .props("dense size=sm")
                    .classes("m-0 p-0 w-auto shrink-1")
                )
                ui.label(label)
                ui.element("div").classes("w-4")

                self.controls_row = ui.row(align_items="center")
                with self.controls_row:
                    self.time_label = ui.label()
                    self.playpause_btn = (
                        ui.icon("play_arrow")
                        .on("click", self.play)
                        .classes("text-xl pr-[2px]" + self.action_btn_classes)
                    )

            wav_path = getattr(self.transcribe, target, "")

            self.waveform = Waveform(
                height=84,
                file=wav_path,
                video_class=self.video_class,
                start_sec=self.transcribe.start_sec,
                end_sec=self.transcribe.end_sec,
                on_play_change=self.on_play_change,
                on_trim_change=self.on_trim_change,
                on_time_change=self.on_time_change,
            )

            ui.timer(0.1, lambda: self.waveform.load(), once=True)  # type: ignore

    def on_trim_change(self, start: float, end: float, final: bool):
        print(start, end, final)

    def on_time_change(self, current: float, total: float):
        self.time_label.text = f"{format_timecode(current)}/{format_timecode(total)}"

    async def on_toggle_enable(self, value: bool):
        if self.switch:
            self.switch.set_value(value)
            if self.waveform:
                await self.waveform.pause()
                set_ignore_pointer(self.waveform, value == False)
            if self.controls_row:
                set_ignore_pointer(self.controls_row, value == False)

    def on_play_change(self, value: bool):
        self.playpause_btn.name = "pause" if value else "play_arrow"
        self.playpause_btn.update()

    async def play(self):
        if self.waveform:
            if self.waveform.is_playing:
                await self.waveform.pause()
            else:
                await self.waveform.play_trim()
