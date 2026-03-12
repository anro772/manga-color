from __future__ import annotations

import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from .gemini import GeminiClient
from .prompts import build_colorize_prompt

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def discover_images(input_path: Path) -> list[Path]:
    """Recursively find all image files in a folder, sorted by path."""
    return sorted(
        f for f in input_path.rglob("*")
        if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
    )


def extract_cbz(cbz_path: Path, extract_to: Path) -> Path:
    """Extract a CBZ (ZIP) archive into extract_to/<stem>/. Returns extraction dir."""
    dest = extract_to / cbz_path.stem
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(cbz_path, "r") as zf:
        zf.extractall(dest)
    return dest


MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


def read_image(image_path: Path) -> tuple[bytes, str]:
    """Read an image file and return (bytes, mime_type) in its native format."""
    mime = MIME_TYPES.get(image_path.suffix.lower(), "image/png")
    return image_path.read_bytes(), mime


def batch_output_path(image_path: Path, input_root: Path, output_root: Path) -> Path:
    """Compute output path preserving subfolder structure, always .png extension."""
    relative = image_path.relative_to(input_root)
    return output_root / relative.with_suffix(".png")


def run_batch(
    input_path: Path,
    output_dir: Path,
    api_key: str,
    model: str,
    series: str | None = None,
    chapter: str | None = None,
    delay: float = 15.0,
    max_retries: int = 5,
    client_class=GeminiClient,
) -> int:
    """Colorize all images in a folder or CBZ. Returns 0 on success, 1 on errors."""
    temp_dir = None
    try:
        if input_path.suffix.lower() == ".cbz":
            temp_dir = Path(tempfile.mkdtemp(prefix="manga-color-"))
            input_root = extract_cbz(input_path, temp_dir)
        elif input_path.is_dir():
            input_root = input_path
        else:
            print(f"Error: {input_path} is not a folder or CBZ file.")
            return 1

        images = discover_images(input_root)
        if not images:
            print(f"No images found in {input_root}")
            return 1

        total = len(images)
        print(f"Found {total} images to colorize.")

        client = client_class(api_key=api_key, model=model)

        errors = []
        for i, image_path in enumerate(images, 1):
            out_path = batch_output_path(image_path, input_root, output_dir)

            if out_path.exists():
                print(f"[{i}/{total}] Skipping (exists): {out_path.name}")
                continue

            page_label = image_path.stem
            prompt = build_colorize_prompt(
                series=series, chapter=chapter, page=page_label,
            )

            print(f"[{i}/{total}] Colorizing: {image_path.name} ...", end=" ", flush=True)
            img_bytes, mime_type = read_image(image_path)
            for attempt in range(max_retries):
                try:
                    colorized = client.generate_colored_page(img_bytes, prompt, mime_type=mime_type)
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    out_path.write_bytes(colorized)
                    print(f"-> {out_path}")
                    break
                except RuntimeError as exc:
                    if "429" in str(exc) and attempt < max_retries - 1:
                        wait = 60 * (2 ** attempt)  # 60, 120, 240, 480s
                        print(f"rate limited, waiting {wait}s ...", end=" ", flush=True)
                        time.sleep(wait)
                    else:
                        print(f"FAILED: {exc}")
                        errors.append((image_path, exc))
                        break
                except Exception as exc:
                    print(f"FAILED: {exc}")
                    errors.append((image_path, exc))
                    break

            # Rate limit delay (skip after last image)
            if i < total:
                time.sleep(delay)

        succeeded = total - len(errors)
        print(f"\nDone: {succeeded}/{total} pages colorized.")
        if errors:
            print("Failed pages:")
            for path, exc in errors:
                print(f"  {path.name}: {exc}")
            return 1
        return 0
    finally:
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
