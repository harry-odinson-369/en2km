from pathlib import Path
from fastapi import HTTPException, FastAPI
from fastapi.responses import FileResponse
from urllib.parse import quote
import base64
import mimetypes


def register_file_serve(app: FastAPI):
    @app.get("/get-file")
    def get_file(token: str):
        try:
            padded = token + "=" * (-len(token) % 4)
            file_path = Path(
                base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
            )
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid path token")

        if not file_path.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

        media_type, _ = mimetypes.guess_type(file_path.name)
        if file_path.suffix.lower() == ".mp4":
            media_type = "video/mp4"
        if file_path.suffix.lower() == ".wav":
            media_type = "audio/wav"

        response = FileResponse(
            file_path,
            media_type=media_type or "application/octet-stream",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )
        # Remove ETag & Last-Modified so Chrome cannot revalidate from disk cache
        if "etag" in response.headers:
            del response.headers["etag"]
        if "last-modified" in response.headers:
            del response.headers["last-modified"]
        return response


def to_url_path(file: str | Path) -> str:
    raw = str(Path(file).expanduser().resolve()).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return f"/get-file?token={quote(b64, safe='')}"
