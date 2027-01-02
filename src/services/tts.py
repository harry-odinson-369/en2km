from pathlib import Path
from typing import Optional

from voxcpm import VoxCPM
import soundfile as sf
import src.utils.path as pathutils

model: Optional[VoxCPM] = None


def warmup(optimize: bool = False, load_denoiser: bool = False):
    global model

    if model is not None:
        return model

    if model is None:
        model = VoxCPM.from_pretrained(
            str(pathutils.get_tts_model_dir()),
            optimize=optimize,
            load_denoiser=load_denoiser,
            device="cuda",
        )

    return model


def generate(
    text: str = "Hi, I am VoxCPM!",
    output: Optional[str | Path] = None,
    infer_ts: Optional[int] = None,
    cfg: Optional[float] = None,
    ref_wav: Optional[str | Path] = None,
    prompt_text: Optional[str] = None,
    prompt_wav: Optional[str | Path] = None,
):
    if model is None:
        raise RuntimeError("warmup must be called before generate!")

    wav = model.generate(
        text=text,
        prompt_text=prompt_text,
        cfg_value=2.0 if cfg is None else cfg,
        normalize=True,
        inference_timesteps=10 if infer_ts is None else infer_ts,
        reference_wav_path=pathutils.validate_file_path(ref_wav),
        prompt_wav_path=pathutils.validate_file_path(prompt_wav),
    )

    output_file = pathutils.resolve_output_file(output)
    sf.write(output_file, wav, model.tts_model.sample_rate)

    return output_file
