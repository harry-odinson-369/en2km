from pathlib import Path
import subprocess
import sys
import shutil
import site
import os

ENV_NAME = "__py__"

PACKAGES: dict[str, str | None] = {
    "nicegui": "4.2.0",
    "voxcpm": "2.0.3",
    "faster-whisper": "1.2.1",
    "soundfile": "0.14.0",
    "google-genai": "3.10.0",
    "uvicorn": "0.57.0",
    "pydub": "0.25.1",
    "audioread": "3.1.0",
    "pywebview": "6.2.1",
    "audio-separator[gpu]": None,
    "nvidia-cublas-cu12": None,
    "nvidia-cudnn-cu12": None,
}

EXTRA_CHECKS: dict[str, list[str]] = {
    "audio-separator[gpu]": ["onnxruntime-gpu"],
}

TORCH_INDEX_URL = "https://download.pytorch.org/whl/cu132"
TORCH_PACKAGES: list[str] = ["torch", "torchaudio", "torchvision"]


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd().resolve()


def find_system_python() -> list[str]:
    if not getattr(sys, "frozen", False):
        return [sys.executable]

    for candidate in ("py", "python"):
        found = shutil.which(candidate)
        if found:
            return [found, "-3.12"] if candidate == "py" else [found]

    raise RuntimeError("Python 3.12 was not found on PATH to create venv.")


def get_installed_version(venv_python: Path, package: str) -> str | None:
    result = subprocess.run(
        [str(venv_python), "-m", "pip", "show", package],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        return None

    for line in result.stdout.splitlines():
        if line.startswith("Version:"):
            return line.split(":", 1)[1].strip()
    return None


def register_nvidia_dlls(site_packages: Path) -> None:
    if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
        nvidia_dir = site_packages / "nvidia"
        for sub in ("cublas", "cudnn"):
            bin_dir = nvidia_dir / sub / "bin"
            if bin_dir.is_dir():
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = (
                    str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
                )


def attach_venv(site_packages: Path, venv_dir: Path) -> None:
    site.addsitedir(str(site_packages))

    scripts_dir = venv_dir / "Scripts"
    os.environ["PATH"] = f"{scripts_dir};{os.environ.get('PATH', '')}"
    if hasattr(os, "add_dll_directory") and scripts_dir.is_dir():
        os.add_dll_directory(str(scripts_dir))

    register_nvidia_dlls(site_packages)


def has_cuda_torch(venv_python: Path) -> bool:
    for pkg in TORCH_PACKAGES:
        version = get_installed_version(venv_python, pkg)
        if version is None or "+cu132" not in version:
            return False
    return True


def install_torch_cuda(venv_python: Path) -> None:
    if has_cuda_torch(venv_python):
        return

    print("Installing CUDA 13.2 builds of torch, torchaudio, and torchvision...")
    subprocess.run(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--force-reinstall",
            "--no-deps",
            *TORCH_PACKAGES,
            "--index-url",
            TORCH_INDEX_URL,
        ],
        check=True,
    )


def setup() -> Path:
    base_dir = get_app_dir()
    venv_dir = base_dir / ENV_NAME
    site_packages = venv_dir / "Lib" / "site-packages"
    venv_python = venv_dir / "Scripts" / "python.exe"

    if os.environ.get("EN2KM_SETUP_DONE") == "1":
        attach_venv(site_packages, venv_dir)
        return site_packages

    os.environ["EN2KM_SETUP_DONE"] = "1"
    print("LOADING...")

    if not site_packages.is_dir():
        print(f"Creating virtual environment in {venv_dir}...")
        subprocess.run([*find_system_python(), "-m", "venv", str(venv_dir)], check=True)

    to_install: list[str] = []
    for pkg_spec, expected_version in PACKAGES.items():
        base_name = pkg_spec.split("[", 1)[0]
        check_names = [base_name, *EXTRA_CHECKS.get(pkg_spec, [])]

        primary_version = get_installed_version(venv_python, base_name)
        all_present = all(
            get_installed_version(venv_python, name) is not None for name in check_names
        )

        if not all_present or (
            expected_version is not None and primary_version != expected_version
        ):
            install_spec = (
                f"{pkg_spec}=={expected_version}"
                if expected_version is not None
                else pkg_spec
            )
            to_install.append(install_spec)

    install_torch_cuda(venv_python)

    if to_install:
        print(f"Installing packages: {', '.join(to_install)}")
        subprocess.run(
            [
                str(venv_python),
                "-m",
                "pip",
                "install",
                "--force-reinstall",
                "--no-deps",
                *to_install,
            ],
            check=True,
        )
    else:
        print("PLEASE WAIT...")

    attach_venv(site_packages, venv_dir)

    return site_packages
