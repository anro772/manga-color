from __future__ import annotations

import json
from pathlib import Path

COLOR_GUIDES_DIR = Path(__file__).resolve().parent.parent.parent / "color_guides"


def load_color_guide(series: str) -> dict | None:
    """Load a color guide JSON for the given series name, if it exists."""
    slug = series.lower().replace(" ", "_")
    guide_path = COLOR_GUIDES_DIR / f"{slug}.json"
    if guide_path.exists():
        return json.loads(guide_path.read_text(encoding="utf-8"))
    return None


def _format_character_colors(guide: dict) -> str:
    """Format character color descriptions from a guide into prompt text."""
    lines = []
    for name, attrs in guide.get("characters", {}).items():
        parts = [f"  {name}:"]
        for key, value in attrs.items():
            parts.append(f"    - {key}: {value}")
        lines.append("\n".join(parts))
    return "\n".join(lines)


def build_colorize_prompt(
    series: str | None = None,
    chapter: str | None = None,
    page: str | None = None,
) -> str:
    sections = [
        "Colorize this black-and-white manga page.",
        "Preserve the original line art, panel composition, shading intent, and pacing.",
        "Keep dialogue balloons and sound effects readable.",
        "Use tasteful, consistent anime-style colors and avoid muddy or oversaturated fills.",
        "Return only the fully colorized page as a PNG image.",
    ]

    # Page context
    context_parts = []
    if series:
        context_parts.append(f"Series: {series}")
    if chapter:
        context_parts.append(f"Chapter: {chapter}")
    if page:
        context_parts.append(f"Page: {page}")
    if context_parts:
        sections.append("Context:\n" + "\n".join(context_parts))

    # Color guide for consistency
    if series:
        guide = load_color_guide(series)
        if guide:
            palette = guide.get("general_palette", "")
            chars = _format_character_colors(guide)
            color_section = (
                "IMPORTANT — Use these exact colors for consistency across all pages:\n"
            )
            if palette:
                color_section += f"\nGeneral palette: {palette}\n"
            if chars:
                color_section += f"\nCharacter reference:\n{chars}"
            sections.append(color_section)

    return "\n\n".join(sections)
