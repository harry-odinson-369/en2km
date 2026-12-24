from __future__ import annotations
from typing import TYPE_CHECKING, Any
if TYPE_CHECKING:
    from src.components.widget_waveform import Waveform

from nicegui import ui
import json
from src.utils.path import get_app_dir

from fastapi import HTTPException, FastAPI
from fastapi.responses import FileResponse
import mimetypes

def register_files_assets(app: FastAPI):
    assets_dir = (get_app_dir() / "__assets__").resolve()

    @app.get("/__assets__/{filename:path}")
    def get_assets(filename: str):
        file_path = (assets_dir / filename).resolve()

        if not file_path.is_relative_to(assets_dir) or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Asset not found")

        if file_path.suffix == ".js":
            media_type = "application/javascript"
        else:
            media_type, _ = mimetypes.guess_type(file_path.name)

        return FileResponse(
            file_path,
            media_type=media_type or "application/octet-stream",
        )


def register_wavform_js() -> None:
    ui.add_head_html(
        """
        <script src="/__assets__/wavesurfer.min.js"></script>
        <script src="/__assets__/regions.min.js"></script>
        """,
        shared=True,
    )


def load_waveform_js(
    host: Waveform,
    audio_url: str | None = None,
    load_regions: bool = True
):
    host_id = host.html_id
    mount_id = host._mount.html_id # type: ignore
    app_dir = get_app_dir()
    js_dir = app_dir / "__assets__" / "waveform.js"
    text = js_dir.read_text(encoding="utf-8")
    js = (
        text.replace('"{HOST_ID}"', json.dumps(host_id))
        .replace('"{MOUNT_ID}"', json.dumps(mount_id))
        .replace('"{AUDIO_URL}"', json.dumps(audio_url or host.file))
        .replace("{HEIGHT}", str(float(host.height)))
        .replace('"{VIDEO_CLASS}"', json.dumps(host.video_class))
        .replace("{START_SEC}", str(float(host.start_sec or 0.0)))
        .replace("{END_SEC}", str(float(host.end_sec or 0.0)))
        .replace('"{SPEED}"', str(float(host.speed)))
    )
    if load_regions == True:
        regs: list[dict[str, Any]] = []
        for r in host.regions:
            regs.append(r.to_dict())
        js = js.replace('"{REGIONS}"', json.dumps(regs))
        js = js.replace('"{FOCUS_REGIONS}"', json.dumps(len(regs) != 0))
    return js
