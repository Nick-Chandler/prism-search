"""The example creator both scripts in this folder operate on.

`save_example.py` writes it; `delete_example.py` removes it. Keeping the handle
here means both act on the same channel.
"""

from yt_api.fetch.channels import get_channels

HANDLE = "@Agent00"


def resolve_channel_id(api_key: str) -> str:
    """Look up HANDLE's ``channel_id`` — one ``channels.list`` unit, no search."""
    channels = get_channels(api_key, handles=[HANDLE], write_json=False)
    if not channels:
        raise ValueError(f"channel not found: {HANDLE}")
    return channels[0]["id"]
