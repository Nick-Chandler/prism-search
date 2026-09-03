---
name: call-stack
description: Given the name of a function in this repo, trace which in-repo functions it calls and render a Mermaid flowchart. API branches end at the raw/ helper and the YouTube Data API endpoint it hits (e.g. channels.list).
---

# call-stack

Produce a Mermaid flowchart of the internal call tree rooted at one function.

## Input

`$ARGUMENTS` is the name of a function or method defined somewhere in this repo — e.g.
`get_uploads`, `Creator.__init__`, `Uploads.add_comments`, `get_channel_comments`.

If the name matches no definition, or matches more than one, say which and stop — don't guess.

## Trace rules

1. Find the definition with Grep (`def <name>` / `def __init__` inside `class <name>`).
2. Walk the calls it makes, recursively, depth-first.
3. **Include a callee only if it is defined in this repo** — under `yt_api/` or `scripts/`.
   Skip everything from the stdlib or third-party packages (`httpx`, `os`,
   `functools`, `collections`, ...). A bare `httpx.Client.get` is never a node.
4. **Stop descending, and mark the branch's last two levels, when you reach the network:**
   - A `raw/` `_request_*` function is a leaf. Give it exactly one child: the YouTube Data API
     endpoint it calls. Read the endpoint URL from that `raw/` module's module-level constant
     (`ENDPOINT`, or `PLAYLIST_ITEMS_ENDPOINT` in `raw/channels.py`) and convert
     `.../youtube/v3/<resource>` → `<resource>.list` (e.g. `channels`, `playlistItems`,
     `videos`, `commentThreads`).
   - `fetch/video_categories.py` has no `raw/` layer — `get_video_categories` issues its GET
     inline, so attach `videoCategories.list` directly to it.
5. De-dupe: if a function is reached twice, reuse its existing node and don't re-expand it. Show
   real recursion as a self-edge.
6. Only trace the implementation asked for. `creator/deprecated/creator.py` (`get_creator`) and
   `creator/Creator.py` (`Creator`) are separate trees — don't merge them.

## Known shape of this codebase (sanity checks, not a substitute for reading the code)

- Layering is `creator/` → `fetch/` → `raw/` → endpoint. Nothing in `creator/` calls `raw/` or
  HTTP directly.
- `fetch/channels.py`: `get_uploads` calls `get_channels` (channel re-resolve) then pages
  `_request_playlist_items` → `playlistItems.list`. `get_channel_comments` →
  `_request_comments_by_channel` → `commentThreads.list`.
- `fetch/videos.py`: `get_videos` → `_request_videos` → `videos.list`. `get_video_comments` →
  `_request_comments_by_video` → `commentThreads.list`.

## Render

Emit a fenced ```mermaid block, `flowchart TD`:

- Give each node a short id (`n1`, `n2`, ...) and a quoted label. Don't put `.`, `__`, or `()`
  in the id.
- In-repo function label: `<path stem>.<func>` — e.g. `fetch.channels.get_channels`,
  `creator.Creator.__init__`, `raw.channels._request_playlist_items`.
- Endpoint node: hexagon, `n7{{"playlistItems.list"}}`.
- Edge is caller → callee: `n1 --> n2`.

Write the block to `call_stacks/<function_name>.md` (create the `call_stacks/` dir if needed;
it's throwaway output). Print the path when done.

## Example output

For `get_uploads`:

```mermaid
flowchart TD
    n1["fetch.channels.get_uploads"] --> n2["fetch.channels.get_channels"]
    n1 --> n3["raw.channels._request_playlist_items"]
    n2 --> n4["raw.channels._request_channels_by_id"]
    n2 --> n5["raw.channels._request_channel_by_handle"]
    n4 --> n6{{"channels.list"}}
    n5 --> n6
    n3 --> n7{{"playlistItems.list"}}
```
