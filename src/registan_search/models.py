"""The record saved for each image. Source values are copied, never guessed."""

import hashlib
import re
from datetime import date
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel, Field


class Licence(BaseModel):
    name: str | None = None
    url: str | None = None
    # restricted: the licence is known but forbids adapted works, which a 3D model may be.
    status: Literal["known", "unknown", "restricted"] = "unknown"


class Sighting(BaseModel):
    """One place an image was found."""

    source: str
    page_url: str
    query: str
    found_on: str


class ImageRecord(BaseModel):
    id: str
    image_url: str
    preview_url: str | None = None  # the source's own small copy, when it names one
    width: int | None = None
    height: int | None = None
    source_sha1: str | None = None
    found_at: list[Sighting] = Field(default_factory=list)
    title: str | None = None
    description: str | None = None
    author: str | None = None
    date_taken: str | None = None
    date_taken_text: str | None = None
    tags: list[str] = Field(default_factory=list)
    licence: Licence = Field(default_factory=Licence)
    judgement: dict | None = None
    status: Literal["candidate", "approved", "rejected", "downloaded"] = "candidate"


def normalise_url(url: str) -> str:
    """Drop the parts of a URL that do not change which image it points to."""
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError(f"not a web address: {url!r}")
    query = [(k, v) for k, v in parse_qsl(parts.query, True) if not k.lower().startswith("utm_")]
    return urlunsplit(("https", parts.netloc.lower(), parts.path, urlencode(query), ""))


def image_id(url: str) -> str:
    return "img_" + hashlib.sha256(normalise_url(url).encode()).hexdigest()[:16]


MONTHS = (
    "january february march april may june july august september october november december"
).split()


def plain_date(text: str | None) -> str | None:
    """Return YYYY, YYYY-MM or YYYY-MM-DD when the text states one exact date, else None.

    "between 1905 and 1915", "before 1900" and "(original upload date)" stay in
    date_taken_text only.
    """
    text = (text or "").strip()
    written = re.fullmatch(
        r"(?:Taken on )?(\d{1,2}) ([A-Za-z]+) (\d{4})(?:, \d\d:\d\d(?::\d\d)?)?"
        r"(?: \((?:UTC|according to Exif data)\))?",
        text,
    )
    if written and written[2].lower() in MONTHS:
        month_number = MONTHS.index(written[2].lower()) + 1
        text = f"{written[3]}-{month_number:02d}-{int(written[1]):02d}"
    match = re.fullmatch(r"(\d{4})(?:-(\d\d)(?:-(\d\d)(?:[ T]\d\d:\d\d.*)?)?)?", text)
    if not match:
        return None
    year, month, day = match.groups()
    try:
        taken = date(int(year), int(month or 1), int(day or 1))
    except ValueError:
        return None
    if not 1839 <= taken.year <= date.today().year:  # photography began in 1839
        return None
    return "-".join(part for part in (year, month, day) if part)


def licence_status(name: str | None) -> Literal["known", "unknown", "restricted"]:
    if not name:
        return "unknown"
    text = name.lower()
    if re.search(r"\bnd\b", text) or "all rights reserved" in text:
        return "restricted"
    return "known"
