import json
from pathlib import Path

from yt_api.utils import write_json

DATA_DIR = Path(__file__).parent.parent / "data"


def test_write_json_writes_to_data_dir():
    filename = "test_write_json_output.json"
    output_path = DATA_DIR / filename
    try:
        write_json([{"a": 1}, {"b": 2}], filename)
        assert json.loads(output_path.read_text(encoding="utf-8")) == [{"a": 1}, {"b": 2}]
    finally:
        output_path.unlink(missing_ok=True)


def test_write_json_does_not_escape_non_ascii():
    filename = "test_write_json_non_ascii.json"
    output_path = DATA_DIR / filename
    try:
        write_json([{"title": "日本語"}], filename)
        text = output_path.read_text(encoding="utf-8")
        assert "日本語" in text
    finally:
        output_path.unlink(missing_ok=True)
