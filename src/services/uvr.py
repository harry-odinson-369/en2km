from pathlib import Path
from typing import Optional
from audio_separator.separator import Separator
import src.utils.path as pathutils
import onnxruntime as ort

separator: Optional[Separator] = None


def warmup():
    global separator

    if separator is not None:
        return separator  

    separator = Separator(
        model_file_dir=str(pathutils.get_uvr_model_dir()),
        output_dir=str(pathutils.get_default_output_dir()),
        use_autocast=True,
        output_format="WAV",
        mdx_params={
            "hop_length": 1024,
            "segment_size": 256,
            "overlap": 0.25,   # Fast overlap for dialogue/dubbing
            "batch_size": 8,     # Processes 8 chunks in parallel on GPU
        },
    )
    separator.load_model(model_filename="UVR-MDX-NET-Inst_HQ_3.onnx")

    return separator


def separate(
    audiofile: str | Path,
    filename: Optional[str] = None,
    output_dir: Optional[str | Path] = None,
) -> dict[str, str]:
    if separator is None:
        raise RuntimeError("warmup must be called before separate!")

    target_dir = Path(output_dir or pathutils.get_default_output_dir())
    target_dir.mkdir(parents=True, exist_ok=True)

    separator.output_dir = str(target_dir)
    if separator.model_instance is not None:
        separator.model_instance.output_dir = str(target_dir)

    audio = pathutils.validate_file_path(audiofile)
    if audio is None:
        raise ValueError("Expected the audio file path, but receiving None!")

    files = separator.separate(audio, pathutils.get_uvr_filenames(filename))
    vo_index = next((i for i, f in enumerate(files) if f.startswith("vocals")), -1)
    in_index = next(
        (i for i, f in enumerate(files) if f.startswith("instrumental")), -1
    )

    return {
        "vocals": str(target_dir / files[vo_index]),
        "instrumental": str(target_dir / files[in_index]),
    }
