"""Wikimedia Commons, through its official API."""

import re
from collections.abc import Iterator
from html.parser import HTMLParser

from .http import PoliteClient
from .models import ImageRecord, Licence, Sighting, image_id, licence_status, plain_date

API = "https://commons.wikimedia.org/w/api.php"
NAME = "wikimedia_commons"
PHOTO_TYPES = {"image/jpeg", "image/png", "image/tiff", "image/webp"}
FIELDS = "ObjectName|ImageDescription|Artist|DateTimeOriginal|LicenseShortName|LicenseUrl"


class Commons:
    name = NAME

    def __init__(self, http: PoliteClient, settings: dict):
        self.http, self.settings = http, settings

    def queries(self) -> Iterator[str]:
        """Every category under the starting ones, then the text searches."""
        level, seen = list(self.settings["categories"]), set(self.settings["exclude_categories"])
        for depth in range(self.settings["max_depth"] + 1):
            following = []
            for category in level:
                if category in seen:
                    continue
                seen.add(category)
                yield category
                if depth < self.settings["max_depth"]:
                    following += self._subcategories(category)
            level = following
        yield from self.settings["queries"]

    def _subcategories(self, category: str) -> list[str]:
        titles, more = [], {}
        while True:
            data = self._call(
                list="categorymembers", cmtype="subcat", cmlimit=500, cmtitle=category, **more
            )
            titles += [item["title"] for item in data["query"]["categorymembers"]]
            if "continue" not in data:
                return titles
            more = data["continue"]

    def page(self, query: str, cursor: dict | None, now: str):
        """Return (raw reply, records, where to continue or None)."""
        if query.startswith("Category:"):
            generator = {
                "generator": "categorymembers",
                "gcmtype": "file",
                "gcmlimit": 50,
                "gcmtitle": query,
            }
        else:
            generator = {
                "generator": "search",
                "gsrnamespace": 6,
                "gsrlimit": 50,
                "gsrsearch": query,
            }
        data = self._call(
            prop="imageinfo",
            iiprop="url|size|mime|sha1|extmetadata",
            iiextmetadatafilter=FIELDS,
            **generator,
            **(cursor or {}),
        )
        pages = data.get("query", {}).get("pages", [])
        records = [r for r in (self._record(page, query, now) for page in pages) if r]
        return data, records, data.get("continue")

    def _call(self, **params) -> dict:
        return self.http.get_json(
            API, {"action": "query", "format": "json", "formatversion": 2, "maxlag": 5, **params}
        )

    @staticmethod
    def _record(page: dict, query: str, now: str) -> ImageRecord | None:
        info = (page.get("imageinfo") or [None])[0]
        if not info or info.get("mime") not in PHOTO_TYPES:
            return None
        meta = {k: plain_text(v.get("value")) for k, v in info.get("extmetadata", {}).items()}
        licence = meta.get("LicenseShortName")
        return ImageRecord(
            id=image_id(info["url"]),
            image_url=info["url"].split("?utm_")[0],
            width=info.get("width"),
            height=info.get("height"),
            source_sha1=info.get("sha1"),
            title=meta.get("ObjectName") or page["title"].removeprefix("File:"),
            description=meta.get("ImageDescription"),
            author=meta.get("Artist"),
            date_taken=plain_date(meta.get("DateTimeOriginal")),
            date_taken_text=meta.get("DateTimeOriginal"),
            licence=Licence(
                name=licence, url=meta.get("LicenseUrl"), status=licence_status(licence)
            ),
            found_at=[
                Sighting(source=NAME, page_url=info["descriptionurl"], query=query, found_on=now)
            ],
        )


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.hidden: list[str] = []

    def handle_starttag(self, tag, attrs):
        style = (dict(attrs).get("style") or "").replace(" ", "")
        if tag in ("style", "script") or (self.hidden and tag == self.hidden[0]):
            self.hidden.append(tag)
        elif not self.hidden and "display:none" in style:
            self.hidden.append(tag)
        elif tag in ("br", "p", "div", "li", "tr", "td"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_text(value: object) -> str | None:
    """Commons values contain HTML. Return the visible text, or None when empty."""
    if value is None:
        return None
    parser = _Text()
    parser.feed(str(value))
    parser.close()
    return re.sub(r"\s+", " ", "".join(parser.parts)).strip() or None
