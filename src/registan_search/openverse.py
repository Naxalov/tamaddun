"""Openverse, through its official API. Mostly returns Flickr images for our queries."""

import os
from collections.abc import Iterator

from .http import PoliteClient
from .models import ImageRecord, Licence, Sighting, image_id, licence_status

API = "https://api.openverse.org/v1/images/"
NAME = "openverse"
PAGE_SIZE = 20  # the largest page allowed without an account


class Openverse:
    name = NAME

    def __init__(self, http: PoliteClient, settings: dict):
        self.http, self.settings = http, settings

    def queries(self) -> Iterator[str]:
        yield from self.settings["queries"]

    def page(self, query: str, cursor: dict | None, now: str):
        """Return (raw reply, records, where to continue or None)."""
        number = (cursor or {}).get("page", 1)
        token = os.environ.get("OPENVERSE_TOKEN")
        data = self.http.get_json(
            API,
            # Commons is searched directly, so do not spend the small allowance on it here.
            {
                "q": query,
                "page": number,
                "page_size": PAGE_SIZE,
                "excluded_source": "wikimedia",
            },
            {"Authorization": f"Bearer {token}"} if token else None,
        )
        records = [self._record(item, query, now) for item in data["results"] if item.get("url")]
        more = {"page": number + 1} if number < data["page_count"] else None
        return data, records, more

    @staticmethod
    def _record(item: dict, query: str, now: str) -> ImageRecord:
        code, version = item.get("license"), item.get("license_version")
        name = None
        if code:
            prefix = "" if code in ("cc0", "pdm") else "CC "
            name = f"{prefix}{code.upper()} {version or ''}".strip()
        return ImageRecord(
            id=image_id(item["url"]),
            image_url=item["url"],
            preview_url=item.get("thumbnail"),
            width=item.get("width"),
            height=item.get("height"),
            title=item.get("title"),
            author=item.get("creator"),
            tags=[tag["name"] for tag in item.get("tags") or [] if tag.get("name")],
            licence=Licence(name=name, url=item.get("license_url"), status=licence_status(name)),
            found_at=[
                Sighting(
                    source=f"{NAME}/{item.get('source')}",
                    page_url=item.get("foreign_landing_url") or item["url"],
                    query=query,
                    found_on=now,
                )
            ],
        )
