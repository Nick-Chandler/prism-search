# Structure of a built `Creator`

```
Creator
├── id                str
├── channel           dict
├── uploads           Uploads
│   ├── items         list[dict]
│   ├── all_items     list[dict]
│   ├── resources     dict[str, dict]
│   └── comments      dict[str, list[dict]]
├── comments          dict[str, list[dict]]   (property -> uploads.comments)
│
├── title             str
├── description       str
├── created_date      str
├── thumbnail_url     str
├── subscriber_count  int
├── view_count        int
├── video_count       int
├── video_titles      list[str]
│
├── to_dict()         dict
└── describe()        None
```

`uploads[i]` / iterating `uploads` yields a `Video`:

```
Video
├── video_id      str
├── title         str
├── description   str
├── published_at  str
├── view_count    int
├── like_count    int
├── duration      str
└── comments      list[dict]
```
