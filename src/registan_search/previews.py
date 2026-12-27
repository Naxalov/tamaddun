"""Fetch small previews. Full-size images are not downloaded."""

from pathlib import Path
from urllib.parse import unquote

from .commons import API
from .commons import NAME as COMMONS
from .http import PoliteClient, SourceError
from .models import ImageRecord

WIDTH = 960  # one of the sizes Commons keeps ready
FILE_PAGE = "https://commons.wikimedia.org/wiki/"


def preview_path(folder: Path, record: ImageRecord) -> Path:
    return folder / f"{record.id}.img"


def preview_urls(
    http: PoliteClient, records: list[ImageRecord], width: int = WIDTH
) -> dict[str, str]:
    """Return image id -> preview URL. Commons is asked for its own.

    Openverse names a preview in its search results. Flickr itself refused most requests.
    """
    urls, titles = {}, {}
    for record in records:
        seen = record.found_at[0]
        if seen.source == COMMONS:
            titles[unquote(seen.page_url.removeprefix(FILE_PAGE)).replace("_", " ")] = record.id
        else:
            urls[record.id] = record.preview_url or record.image_url
    names = list(titles)
    for start in range(0, len(names), 50):
        data = http.get_json(
            API,
            {
                "action": "query",
                "format": "json",
                "formatversion": 2,
                "maxlag": 5,
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": width,
                "titles": "|".join(names[start : start + 50]),
            },
        )
        for page in data["query"]["pages"]:
            info = (page.get("imageinfo") or [{}])[0]
            if page["title"] in titles and info.get("thumburl"):
                urls[titles[page["title"]]] = info["thumburl"]
    return urls


def fetch_previews(http: PoliteClient, records: list[ImageRecord], folder: Path) -> list[str]:
    """Save every missing preview. Return one line per image that could not be fetched."""
    folder.mkdir(parents=True, exist_ok=True)
    missing = [r for r in records if not preview_path(folder, r).exists()]
    problems = []
    urls = preview_urls(http, missing) if missing else {}
    for number, record in enumerate(missing, 1):
        try:
            if record.id not in urls:
                raise SourceError("the source offers no preview")
            data = http.get_image(urls[record.id])
        except SourceError as error:
            problems.append(f"{record.id}: {error}")
            print(f"  preview {number}/{len(missing)} {record.id} ERROR {error}", flush=True)
            if type(error) is not SourceError:  # LimitReached: stop asking
                break
            continue
        path = preview_path(folder, record)
        path.with_suffix(".tmp").write_bytes(data)
        path.with_suffix(".tmp").replace(path)
        print(f"  preview {number}/{len(missing)} {record.id}", flush=True)
    return problems
