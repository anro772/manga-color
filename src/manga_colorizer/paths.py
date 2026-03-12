from __future__ import annotations

from pathlib import Path


def validate_png_input(input_path: Path | str) -> Path:
    path = Path(input_path)
    if path.suffix.lower() != ".png":
        raise ValueError("Input file must be a PNG file.")
    return path


def default_output_path(
    input_path: Path | str,
    output_path: Path | str | None = None,
    output_root: Path | str = "output",
) -> Path:
    if output_path is not None:
        return Path(output_path)
    return Path(output_root) / Path(input_path).name
