"""Shared helpers for the yt_api fetchers."""

import json
from pathlib import Path


def write_json(data: list[dict[str, object]], filename: str) -> None:
    """Write data as JSON to data/<filename>."""
    output = Path(__file__).parent.parent / "data" / filename
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
