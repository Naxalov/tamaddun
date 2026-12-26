"""Run the search: python -m registan_search.cli, or `uv run registan-search`."""

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx

from .commons import Commons
from .http import USER_AGENT, LimitReached, PoliteClient, SourceError
from .openverse import Openverse
from .store import Store

CONNECTORS = {"wikimedia_commons": Commons, "openverse": Openverse}


def search_source(source, store: Store, run_dir: Path) -> dict:
    """Run every unfinished query of one source. A failure is reported, not raised."""
    raw_dir = run_dir / "raw" / source.name
    raw_dir.mkdir(parents=True, exist_ok=True)
    report = {"pages": 0, "new_images": 0, "skipped_done": 0, "stopped": None, "errors": []}
    try:
        for query in source.queries():
            cursor, done = store.progress(source.name, query)
            if done:
                report["skipped_done"] += 1
                continue
            results = new = 0
            try:
                while not done:
                    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
                    raw, records, cursor = source.page(query, cursor, now)
                    report["pages"] += 1
                    (raw_dir / f"{report['pages']:04d}.json").write_text(
                        json.dumps(raw, ensure_ascii=False), encoding="utf-8"
                    )
                    results += len(records)
                    new += store.save_page(source.name, query, records, cursor)
                    done = cursor is None
            except LimitReached:
                raise
            except SourceError as error:
                report["errors"].append(f"{query}: {error}")
                print(f"  {source.name} | {query} | ERROR {error}", flush=True)
            finally:
                report["new_images"] += new
                line = {
                    "source": source.name,
                    "query": query,
                    "results": results,
                    "new_images": new,
                    "finished": done,
                }
                with (run_dir / "queries.jsonl").open("a", encoding="utf-8") as file:
                    file.write(json.dumps(line, ensure_ascii=False) + "\n")
            print(f"  {source.name} | {query} | {results} results, {new} new", flush=True)
    except (SourceError, KeyError, TypeError, ValueError) as error:
        report["stopped"] = f"{type(error).__name__}: {error}"
        print(f"  {source.name} stopped: {report['stopped']}", flush=True)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/search"))
    parser.add_argument("--source", choices=CONNECTORS, action="append")
    parser.add_argument(
        "--refresh", action="store_true", help="repeat finished queries to find newly added images"
    )
    args = parser.parse_args(argv)

    settings = json.loads((args.data / "sources.json").read_text(encoding="utf-8"))
    names = [n for n in args.source or CONNECTORS if settings.get(n, {}).get("enabled")]
    if not names:
        parser.error("no enabled source to search")

    run = datetime.now(UTC).strftime("%Y-%m-%dT%H%M%S.%fZ")
    run_dir = args.data / "runs" / run
    run_dir.mkdir(parents=True)
    store = Store(args.data / "collection.db")
    try:
        if args.refresh:
            store.reset_progress()
        with httpx.Client(
            headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True
        ) as client:
            reports = {
                name: search_source(
                    CONNECTORS[name](PoliteClient(client), settings[name]), store, run_dir
                )
                for name in names
            }
        store.tidy(settings.get("wikimedia_commons", {}).get("reject_category_words", []))
        total = store.export(args.data / "candidates.jsonl")
        records = store.records()
    finally:
        store.close()

    summary = {
        "run": run,
        "sources": reports,
        "total_images": total,
        "status": dict(Counter(record.status for record in records)),
        "licences": dict(Counter(record.licence.status for record in records)),
    }
    (run_dir / "run.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if any(r["stopped"] or r["errors"] for r in reports.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
