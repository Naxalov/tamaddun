"""Download large photos from our list, one at a time.

uv run python scripts/download_photos.py data/raw/sher-dor
uv run python scripts/download_photos.py data/raw/registan --rest --max-gb 8

Takes photos from 2000 or later with Sher-Dor in the title and a known licence, largest first.
Wikimedia asks scripts to prefer its ready-made copies, so photos wider than 3840 pixels are
fetched at that width; smaller ones are originals, checked against the source's checksum.
Its rules: https://wikitech.wikimedia.org/wiki/Robot_policy
sources.jsonl in the same folder keeps
the web page, author, licence and date of every photo. Run it again to continue.
"""

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

import httpx

from registan_search.http import (
    WIKIMEDIA_AGENT,
    LimitReached,
    PoliteClient,
    SourceError,
    Unreachable,
)
from registan_search.models import ImageRecord
from registan_search.previews import preview_urls

LIST = Path("data/search/candidates.jsonl")
WIDTH = 3840  # the largest copy Wikimedia keeps ready; COLMAP shrinks photos to 3200 anyway
MIN_SIDE = 1600
NAMES = re.compile(r"\b(sher|shir|cher)[\W_]*d[ao]r|шер[\W_]*дор", re.IGNORECASE)


def choose(records: list[ImageRecord], count: int) -> list[ImageRecord]:
    chosen = [
        r
        for r in records
        if NAMES.search(r.title or "")
        and r.licence.status == "known"
        and (r.date_taken or "")[:4] >= "2000"
        and r.source_sha1
    ]
    chosen.sort(key=lambda r: (-(r.width or 0) * (r.height or 0), r.id))
    return chosen[:count]


def choose_rest(records: list[ImageRecord], already: set[str]) -> list[ImageRecord]:
    """Every other photo of the Registan from 2000 or later that is large enough for 3D."""
    chosen = [
        r
        for r in records
        if r.id not in already
        and r.licence.status == "known"
        and (r.date_taken or "")[:4] >= "2000"
        and max(r.width or 0, r.height or 0) >= MIN_SIDE
    ]
    chosen.sort(key=lambda r: (-(r.width or 0) * (r.height or 0), r.id))
    return chosen


def download(
    http: PoliteClient,
    records: list[ImageRecord],
    folder: Path,
    limit: int,
    api: PoliteClient | None = None,
) -> tuple[list[ImageRecord], list[str]]:
    """Return the photos now in the folder and one line per problem. Never exceed limit bytes.

    LimitReached and Unreachable are raised: photos so far are saved, call again later.
    api is for asking addresses, which needs a shorter pause than the photos.
    """
    folder.mkdir(parents=True, exist_ok=True)
    total = sum(p.stat().st_size for p in folder.glob("*.jpg"))
    saved, problems = [], []
    missing = [r for r in records if not (folder / f"{r.id}.jpg").exists()]
    urls = preview_urls(api or http, missing, WIDTH) if missing else {}
    for number, record in enumerate(records, 1):
        path = folder / f"{record.id}.jpg"
        if path.exists():
            saved.append(record)
            continue
        url = urls.get(record.id, record.image_url)
        try:
            data = http.get_image(url)
        except (LimitReached, Unreachable):
            raise
        except SourceError as error:
            problems.append(f"{record.id}: {error}")
            continue
        is_copy = "/thumb/" in url
        # Flickr gives no checksum.
        if (
            record.source_sha1
            and not is_copy
            and hashlib.sha1(data).hexdigest() != record.source_sha1
        ):
            problems.append(f"{record.id}: file does not match the source's checksum")
            continue
        if total + len(data) > limit:
            problems.append(f"stopped at {record.id}: size limit reached")
            break
        save(path, data)
        total += len(data)
        saved.append(record)
        write_sources(folder, records)
        print(f"{number}/{len(records)} {total / 1e6:.0f} MB", flush=True)
    write_sources(folder, records)
    return saved, problems


def write_sources(folder: Path, records: list[ImageRecord]) -> None:
    """List every photo in the folder, so an interrupted run still leaves a complete list."""
    lines = [
        r.model_dump_json(exclude={"judgement", "status", "preview_url"}) + "\n"
        for r in records
        if (folder / f"{r.id}.jpg").exists()
    ]
    save(folder / "sources.jsonl", "".join(lines).encode())


def save(path: Path, data: bytes) -> None:
    """Never leave half a file, even when the power goes off."""
    draft = path.with_suffix(".tmp")
    with draft.open("wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    draft.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download large Registan photos.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--count", type=int, default=202)
    parser.add_argument("--rest", action="store_true", help="all other large Registan photos")
    parser.add_argument("--max-gb", type=float, default=3.0)
    parser.add_argument("--pause", type=float, default=10.0, help="seconds between photos")
    args = parser.parse_args()
    records = [ImageRecord.model_validate_json(x) for x in LIST.read_text().splitlines()]
    chosen = choose(records, args.count)
    if args.rest:
        chosen = choose_rest(records, {r.id for r in chosen})
    with httpx.Client(
        headers={"User-Agent": WIKIMEDIA_AGENT}, timeout=120, follow_redirects=True
    ) as client:
        http = PoliteClient(client, pause=args.pause, attempts=8)
        try:
            saved, problems = download(
                http, chosen, args.folder, int(args.max_gb * 1e9), PoliteClient(client)
            )
        except SourceError as error:
            sys.exit(f"Stopped, run it again later: {error}")
    print(f"{len(saved)} of {len(chosen)} photos in {args.folder}")
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    main()
