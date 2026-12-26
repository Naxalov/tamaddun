"""SQLite store: images, where each was found, and how far every query has got."""

import json
import os
import sqlite3
from pathlib import Path

from .models import ImageRecord, Sighting, plain_date

SCHEMA = """
CREATE TABLE IF NOT EXISTS images (id TEXT PRIMARY KEY, sha1 TEXT, record TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS images_sha1 ON images (sha1);
CREATE TABLE IF NOT EXISTS sightings (
  image_id TEXT NOT NULL REFERENCES images (id), source TEXT NOT NULL, page_url TEXT NOT NULL,
  query TEXT NOT NULL, found_on TEXT NOT NULL,
  PRIMARY KEY (image_id, source, page_url, query)
);
CREATE TABLE IF NOT EXISTS progress (
  source TEXT NOT NULL, query TEXT NOT NULL, cursor TEXT, done INTEGER NOT NULL,
  PRIMARY KEY (source, query)
);
"""


class Store:
    def __init__(self, path: Path | str):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def save_page(
        self, source: str, query: str, records: list[ImageRecord], cursor: dict | None
    ) -> int:
        """Save one page of results and the place to continue from, together."""
        with self.db:
            new = sum(self._add(record) for record in records)
            self.db.execute(
                "INSERT OR REPLACE INTO progress VALUES (?, ?, ?, ?)",
                (source, query, json.dumps(cursor) if cursor else None, cursor is None),
            )
        return new

    def _add(self, record: ImageRecord) -> bool:
        row = self.db.execute(
            "SELECT id, record FROM images WHERE id = ? OR (sha1 IS NOT NULL AND sha1 = ?) "
            "ORDER BY id = ? DESC",
            (record.id, record.source_sha1, record.id),
        ).fetchone()
        found = record.model_dump(exclude={"found_at"})
        if row:
            # Keep what is saved and only fill gaps, so a review decision is never overwritten.
            saved = json.loads(row[1])
            merged = {k: v if saved.get(k) in (None, []) else saved[k] for k, v in found.items()}
            if saved["licence"]["status"] == "unknown":
                merged["licence"] = found["licence"]
            merged["id"] = row[0]
            found = merged
        self.db.execute(
            "INSERT OR REPLACE INTO images VALUES (?, ?, ?)",
            (found["id"], found["source_sha1"], json.dumps(found, ensure_ascii=False)),
        )
        self.db.executemany(
            "INSERT OR IGNORE INTO sightings VALUES (?, ?, ?, ?, ?)",
            [(found["id"], s.source, s.page_url, s.query, s.found_on) for s in record.found_at],
        )
        return row is None

    def progress(self, source: str, query: str) -> tuple[dict | None, bool]:
        row = self.db.execute(
            "SELECT cursor, done FROM progress WHERE source = ? AND query = ?", (source, query)
        ).fetchone()
        return (json.loads(row[0]) if row[0] else None, bool(row[1])) if row else (None, False)

    def reset_progress(self) -> None:
        with self.db:
            self.db.execute("DELETE FROM progress")

    def tidy(self, reject_words: list[str]) -> int:
        """Read dates again and reject candidates found in an unwanted category."""
        rejected = 0
        with self.db:
            for image_id, text in self.db.execute("SELECT id, record FROM images").fetchall():
                record = json.loads(text)
                record["date_taken"] = record["date_taken"] or plain_date(record["date_taken_text"])
                queries = self.db.execute(
                    "SELECT query FROM sightings WHERE image_id = ?", (image_id,)
                ).fetchall()
                unwanted = any(
                    query.startswith("Category:") and word.lower() in query.lower()
                    for (query,) in queries
                    for word in reject_words
                )
                if unwanted and record["status"] == "candidate":
                    record["status"] = "rejected"
                    rejected += 1
                self.db.execute(
                    "UPDATE images SET record = ? WHERE id = ?",
                    (json.dumps(record, ensure_ascii=False), image_id),
                )
        return rejected

    def save_judgement(self, image_id: str, judgement: dict) -> None:
        """Store an AI opinion beside the source values. It never changes the status."""
        with self.db:
            row = self.db.execute("SELECT record FROM images WHERE id = ?", (image_id,)).fetchone()
            if row is None:
                raise KeyError(image_id)
            record = json.loads(row[0]) | {"judgement": judgement}
            self.db.execute(
                "UPDATE images SET record = ? WHERE id = ?",
                (json.dumps(record, ensure_ascii=False), image_id),
            )

    def records(self) -> list[ImageRecord]:
        sightings: dict[str, list[Sighting]] = {}
        for image_id, source, page_url, query, found_on in self.db.execute(
            "SELECT * FROM sightings ORDER BY image_id, source, page_url, query"
        ):
            sightings.setdefault(image_id, []).append(
                Sighting(source=source, page_url=page_url, query=query, found_on=found_on)
            )
        return [
            ImageRecord(**json.loads(record), found_at=sightings.get(image_id, []))
            for image_id, record in self.db.execute("SELECT id, record FROM images ORDER BY id")
        ]

    def export(self, path: Path) -> int:
        records = self.records()
        temporary = path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(record.model_dump_json() + "\n")
        os.replace(temporary, path)
        return len(records)
