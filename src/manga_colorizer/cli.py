from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .batch import run_batch
from .config import resolve_api_key
from .gemini import DEFAULT_MODEL, GeminiClient
from .paths import default_output_path, validate_png_input
from .prompts import build_colorize_prompt


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--series", help="Optional series name for prompt guidance.")
    parser.add_argument("--chapter", help="Optional chapter label for prompt guidance.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Gemini image model to call.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manga colorizer powered by Gemini.")
    subparsers = parser.add_subparsers(dest="command")

    # Single file colorization
    cp = subparsers.add_parser("colorize", help="Colorize a single manga PNG.")
    cp.add_argument("input_path", help="Path to the source PNG page.")
    cp.add_argument("-o", "--output", dest="output_path", help="Path for the colorized PNG.")
    _add_common_args(cp)

    # Batch colorization
    bp = subparsers.add_parser("batch", help="Colorize a folder or CBZ of manga pages.")
    bp.add_argument("input_path", help="Path to folder or CBZ file.")
    bp.add_argument("-o", "--output-dir", default="output", help="Output directory root.")
    bp.add_argument("--delay", type=float, default=15.0,
                    help="Seconds between API calls (default: 15).")
    _add_common_args(bp)

    return parser


def main(
    argv: Sequence[str] | None = None,
    prompt_func=input,
    client_class=GeminiClient,
) -> int:
    parser = build_parser()

    # Backward compat: if first arg isn't a subcommand, assume "colorize"
    effective_argv = list(argv) if argv is not None else sys.argv[1:]
    if effective_argv and effective_argv[0] not in ("colorize", "batch", "-h", "--help"):
        effective_argv = ["colorize"] + effective_argv

    args = parser.parse_args(effective_argv)

    if args.command == "batch":
        return _run_batch(args, prompt_func, client_class)
    elif args.command == "colorize":
        return _run_colorize(args, prompt_func, client_class)
    else:
        parser.print_help()
        return 0


def _run_colorize(args, prompt_func, client_class) -> int:
    input_path = validate_png_input(Path(args.input_path))
    if not input_path.exists():
        raise FileNotFoundError(f"Input file was not found: {input_path}")

    output_path = default_output_path(input_path, args.output_path)
    prompt = build_colorize_prompt(series=args.series, chapter=args.chapter)

    api_key = resolve_api_key(dotenv_path=Path(".env"), prompt_func=prompt_func)
    client = client_class(api_key=api_key, model=args.model)
    colorized_bytes = client.generate_colored_page(input_path.read_bytes(), prompt)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(colorized_bytes)
    print(f"Saved colorized page to {output_path}")
    return 0


def _run_batch(args, prompt_func, client_class) -> int:
    input_path = Path(args.input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input not found: {input_path}")

    api_key = resolve_api_key(dotenv_path=Path(".env"), prompt_func=prompt_func)

    return run_batch(
        input_path=input_path,
        output_dir=Path(args.output_dir),
        api_key=api_key,
        model=args.model,
        series=args.series,
        chapter=args.chapter,
        delay=args.delay,
        client_class=client_class,
    )
