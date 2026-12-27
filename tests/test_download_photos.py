import hashlib
import importlib.util
import json
from pathlib import Path

import httpx

from registan_search.http import PoliteClient
from registan_search.models import ImageRecord, Licence, Sighting, image_id

SCRIPT = Path(__file__).parents[1] / "scripts" / "download_photos.py"
spec = importlib.util.spec_from_file_location("download_photos", SCRIPT)
photos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(photos)

DATA = b"x" * 100


def record(name, title="Sher-Dor Madrasa", taken="2015", status="known", side=10, data=DATA):
    url = f"https://x.org/{name}.jpg"
    return ImageRecord(
        id=image_id(url),
        image_url=url,
        width=side,
        height=side,
        source_sha1=hashlib.sha1(data).hexdigest(),
        title=title,
        author="A",
        date_taken=taken,
        found_at=[Sighting(source="s", page_url="https://x.org/p", query="q", found_on="now")],
        licence=Licence(name="CC0", status=status),
    )


def client(handler):
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return PoliteClient(http, pause=0, sleep=lambda s: None)


def image(request):
    return httpx.Response(200, content=DATA, headers={"Content-Type": "image/jpeg"})


def test_choose_keeps_modern_known_licence_photos_largest_first():
    small, large = record("a"), record("b", title="Медресе Шердор", side=20)
    others = [
        record("c", taken="1911"),
        record("d", status="unknown"),
        record("e", title="Ulugh Beg Madrasa"),
    ]
    assert photos.choose([small, large, *others], 10) == [large, small]
    assert photos.choose([small, large], 1) == [large]


def test_download_saves_photos_with_sources_and_continues(tmp_path):
    records = [record("a"), record("b")]
    saved, problems = photos.download(client(image), records, tmp_path, 1000)
    assert (saved, problems) == (records, [])
    lines = [json.loads(x) for x in (tmp_path / "sources.jsonl").read_text().splitlines()]
    assert [x["licence"]["name"] for x in lines] == ["CC0", "CC0"]

    def refuse(request):
        raise AssertionError("asked again for a saved photo")

    assert photos.download(client(refuse), records, tmp_path, 1000) == (records, [])


def test_size_limit_is_never_passed(tmp_path):
    records = [record("a"), record("b")]
    saved, problems = photos.download(client(image), records, tmp_path, 150)
    assert len(saved) == 1 and "size limit" in problems[0]
    assert len(list(tmp_path.glob("*.jpg"))) == 1


def test_damaged_or_missing_files_are_reported_and_not_kept(tmp_path):
    def handler(request):
        return image(request) if "a.jpg" in str(request.url) else httpx.Response(404)

    records = [record("a", data=b"other"), record("b")]
    saved, problems = photos.download(client(handler), records, tmp_path, 1000)
    assert saved == [] and "checksum" in problems[0] and "404" in problems[1]
    assert not list(tmp_path.glob("*.jpg"))


def test_wikimedia_photos_come_as_ready_made_copies(tmp_path):
    page = "https://commons.wikimedia.org/wiki/File:Big.jpg"
    seen = Sighting(source="wikimedia_commons", page_url=page, query="q", found_on="now")
    big = record("a", data=b"the original").model_copy(update={"found_at": [seen]})
    copy = "https://upload.wikimedia.org/thumb/Big.jpg/3840px-Big.jpg"
    asked = []

    def handler(request):
        asked.append(str(request.url))
        if "api.php" in str(request.url):
            assert request.url.params["iiurlwidth"] == "3840"
            pages = [{"title": "File:Big.jpg", "imageinfo": [{"thumburl": copy}]}]
            return httpx.Response(200, json={"query": {"pages": pages}})
        return image(request)

    assert photos.download(client(handler), [big], tmp_path, 1000) == ([big], [])
    assert asked[-1] == copy


def test_rest_takes_other_large_photos_once():
    done = record("a", side=2000)
    other = record("b", title="Ulugh Beg Madrasa", side=2000)
    small, old = record("c", side=800), record("d", side=2000, taken="1911")
    assert photos.choose_rest([done, other, small, old], {done.id}) == [other]


def test_sources_are_saved_before_the_run_ends(tmp_path):
    def handler(request):
        if "b.jpg" in str(request.url):
            assert len((tmp_path / "sources.jsonl").read_text().splitlines()) == 1
        return image(request)

    records = [record("a"), record("b")]
    assert photos.download(client(handler), records, tmp_path, 1000) == (records, [])
