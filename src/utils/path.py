from pathlib import Path
from typing import Optional
from datetime import datetime
import sys


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd().resolve()


def get_default_output_dir():
    dir = get_app_dir() / ".output"
    dir.mkdir(parents=True, exist_ok=True)
    return dir


def get_models_dir(model_name: Optional[str | Path] = None) -> Path:
    app_dir = get_app_dir()
    models_path = Path(app_dir).joinpath("__models__")
    models_path.mkdir(parents=True, exist_ok=True)
    if model_name is None:
        return models_path
    return models_path.joinpath(model_name)


def get_tts_model_dir():
    return (
        get_models_dir()
        / "voxcpm2"
        / "snapshots"
        / "7936080b41163874f38610f46f438e2c0757f9fd"
    )


def get_uvr_model_dir():
    return get_models_dir() / "uvr"


def get_stt_model_dir():
    return (
        get_models_dir()
        / "faster-whisper-large-v3-turbo"
        / "snapshots"
        / "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf"
    )


def resolve_output_file(
    output: Optional[str | Path] = None, extension: Optional[str] = "wav"
) -> str:
    """Resolve the output path, generating a unique filename if None is passed."""

    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output_path = get_default_output_dir().joinpath(f"{timestamp}.{extension}")
    else:
        output_path = Path(output)
        if output_path.is_dir() or output_path.suffix == "":
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            output_path = output_path.joinpath(f"{timestamp}.{extension}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    return str(output_path)


def get_output_dir(file: Path | str, include_folder_name: bool = True):
    file_path = Path(file)
    extension = file_path.suffix.split(".")[0]
    output = file_path.parent / ".output"
    if include_folder_name == True:
        return output / file_path.name.replace(f".{extension}", f"_{extension}")
    return output


def get_uvr_filenames(filename: Optional[str] = None) -> object:
    """Resolve the output filename to unique."""
    name = filename
    if name is None:
        name = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return {
        "Vocals": f"vocals_{name.lower()}",
        "Instrumental": f"instrumental_{name.lower()}",
    }


def validate_file_path(
    file_path: Optional[str | Path],
    allowed_exts: Optional[tuple[str, ...]] = None,
    required: bool = False,
) -> Optional[str]:
    """Validate a file path (str or Path) and return a resolved string path."""
    if file_path is None:
        if required:
            raise ValueError("A valid file path is required, but got None.")
        return None

    path = Path(file_path).expanduser()

    if not path.exists():
        raise FileNotFoundError(f"File does not exist: {path}")

    if not path.is_file():
        raise IsADirectoryError(f"Expected a file, but got a directory: {path}")

    if allowed_exts:
        normalized_exts = tuple(
            ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            for ext in allowed_exts
        )
        if path.suffix.lower() not in normalized_exts:
            raise ValueError(
                f"Invalid file type '{path.suffix}'. Allowed: {normalized_exts}"
            )

    return str(path.resolve())
