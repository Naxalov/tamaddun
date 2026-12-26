"""Send 10 Registan queries to the local SearXNG Google Images engine.

Saves the untouched replies and a summary. Downloads no images. Stops at the
first query the engine reports as failed or blocked. Standard library only.

Usage: python3 scripts/test_google_images.py
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

SEARXNG = "http://127.0.0.1:8899/search"
PAUSE_SECONDS = 4
QUERIES = [
    ("en", "Registan Square Samarkand"),
    ("en", "Sher-Dor Madrasa facade"),
    ("en", "Ulugh Beg Madrasa Samarkand"),
    ("en", "Tilya-Kori Madrasa interior"),
    ("en", "Registan Samarkand night"),
    ("en", "Registan Samarkand snow winter"),
    ("en", "Registan Samarkand 1900 old photograph"),
    ("en", "Registan Samarkand aerial view"),
    ("ru", "Регистан Самарканд старые фото"),
    ("uz", "Registon maydoni Samarqand"),
]


def search(language: str, query: str) -> dict:
    params = urllib.parse.urlencode(
        {"q": query, "categories": "images", "language": language, "format": "json"}
    )
    with urllib.request.urlopen(f"{SEARXNG}?{params}", timeout=30) as reply:
        return json.load(reply)


def main() -> int:
    run = datetime.now(UTC).strftime("%Y-%m-%dT%H%M%SZ")
    run_dir = Path(__file__).resolve().parent.parent / "data/search/runs" / run
    raw_dir = run_dir / "raw/google_images"
    raw_dir.mkdir(parents=True)

    rows, seen, stopped = [], set(), None
    for number, (language, query) in enumerate(QUERIES, 1):
        if number > 1:
            time.sleep(PAUSE_SECONDS)
        started = time.monotonic()
        try:
            reply = search(language, query)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            stopped = f"query {number}: {error}"
            break
        (raw_dir / f"{number:02d}.json").write_text(
            json.dumps(reply, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        urls = {r["img_src"] for r in reply["results"] if r.get("img_src")}
        row = {
            "query": query,
            "language": language,
            "results": len(reply["results"]),
            "new_images": len(urls - seen),
            "seconds": round(time.monotonic() - started, 1),
            "engine_errors": reply.get("unresponsive_engines", []),
        }
        seen |= urls
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        if row["engine_errors"]:
            stopped = f"query {number}: {row['engine_errors']}"
            break

    summary = {"run": run, "unique_images": len(seen), "stopped": stopped, "queries": rows}
    (run_dir / "run.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"unique images: {len(seen)}; stopped early: {stopped}; saved in {run_dir}")
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
