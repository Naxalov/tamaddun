"""Put the hand-check page, its 100 previews and their source text in one folder.

The AI answers are left out on purpose, so they cannot influence the person.
Run: uv run python scripts/build_check_page.py
"""

import json
import shutil
from pathlib import Path

from registan_search.previews import preview_path
from registan_search.store import Store

DATA = Path("data/search")
OUT = DATA / "previews" / "page"
TYPES = {b"\xff\xd8\xff": "jpg", b"\x89PN": "png", b"RIF": "webp", b"GIF": "gif"}

sample = json.loads((DATA / "check/sample.json").read_text(encoding="utf-8"))
store = Store(DATA / "collection.db")
records = {r.id: r for r in store.records()}
store.close()

shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)
items, missing = [], []
for row in sample:
    record = records[row["id"]]
    source = preview_path(DATA / "previews", record)
    if not source.exists():
        missing.append(record.id)
        continue
    name = f"{len(items) + 1}.{TYPES[source.read_bytes()[:3]]}"
    shutil.copyfile(source, OUT / name)
    queries = {s.query for s in record.found_at if s.query.startswith("Category:")}
    items.append(
        {
            "id": record.id,
            "file": name,
            "title": record.title,
            "description": (record.description or "")[:800],
            "date": record.date_taken_text,
            "categories": "; ".join(sorted(q.removeprefix("Category:") for q in queries)),
            "author": record.author,
            "licence": record.licence.name,
            "page": record.found_at[0].page_url,
        }
    )
lines = ",\n".join(json.dumps(item, ensure_ascii=False) for item in items)
(OUT / "items.json").write_text(f"[\n{lines}\n]\n", encoding="utf-8")
shutil.copyfile(DATA / "check/index.html", OUT / "index.html")
size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
print(f"{len(items)} images, {size / 1e6:.1f} MB in {OUT}; {len(missing)} without a preview")
