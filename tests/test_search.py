import json

import httpx
import pytest

from registan_search import cli
from registan_search.commons import Commons, plain_text
from registan_search.http import LimitReached, PoliteClient, SourceError
from registan_search.models import (
    ImageRecord,
    Licence,
    Sighting,
    image_id,
    licence_status,
    normalise_url,
    plain_date,
)
from registan_search.openverse import Openverse
from registan_search.store import Store

NOW = "2026-12-26T12:00:00Z"


def polite(handler, **options):
    waits = []
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return PoliteClient(client, pause=0, sleep=waits.append, **options), waits


def record(url="https://x.org/a.jpg", query="q", **fields):
    seen = Sighting(source="s", page_url="https://x.org/p", query=query, found_on=NOW)
    return ImageRecord(id=image_id(url), image_url=url, found_at=[seen], **fields)


def commons_file(name, mime="image/jpeg", **meta):
    return {
        "title": f"File:{name}",
        "imageinfo": [
            {
                "url": f"https://upload.wikimedia.org/{name}?utm_source=commons",
                "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{name}",
                "mime": mime,
                "sha1": f"sha-{name}",
                "width": 10,
                "height": 20,
                "extmetadata": {k: {"value": v} for k, v in meta.items()},
            }
        ],
    }


def openverse_item(number, **fields):
    return {
        "url": f"https://live.staticflickr.com/{number}.jpg",
        "foreign_landing_url": f"https://www.flickr.com/{number}",
        "source": "flickr",
        "license": "by-nc-nd",
        "license_version": "2.0",
        "title": "Registan",
        **fields,
    }


# --- records -----------------------------------------------------------------


def test_tracking_parameters_do_not_make_a_new_image():
    assert image_id("http://X.org/a.jpg?utm_source=z#top") == image_id("https://x.org/a.jpg")
    assert image_id("https://x.org/a?id=1") != image_id("https://x.org/a?id=2")


@pytest.mark.parametrize("bad", ["", "javascript:alert(1)", "/relative.jpg"])
def test_non_web_addresses_are_refused(bad):
    with pytest.raises(ValueError):
        normalise_url(bad)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2023-02-03 10:00:57", "2023-02-03"),
        ("1910", "1910"),
        ("1905-07", "1905-07"),
        ("between 1905 and 1915", None),
        ("0000-00-00 00:00:00", None),
        ("2023-02-31", None),
        ("1420", None),
        ("Taken on 5 July 2023, 12:09:21", "2023-07-05"),
        ("16 June 2009, 10:11:12 (UTC)", "2009-06-16"),
        ("20 October 2012 (original upload date)", None),
        ("before 31 December 1890", None),
        ("31 February 2020", None),
        (None, None),
    ],
)
def test_only_exact_dates_become_dates(text, expected):
    assert plain_date(text) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (None, "unknown"),
        ("CC BY-SA 4.0", "known"),
        ("CC BY-NC-ND 2.0", "restricted"),
        ("Public domain", "known"),
    ],
)
def test_licence_status(name, expected):
    assert licence_status(name) == expected


def test_html_is_reduced_to_visible_text():
    html = '<p>Old<br>photo</p><div style="display: none;">date QS:P571</div>'
    assert plain_text(html) == "Old photo"
    assert plain_text("<span></span>") is None


# --- requests ----------------------------------------------------------------


def test_waits_as_long_as_the_source_asks_then_continues():
    replies = iter(
        [httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json={})]
    )
    http, waits = polite(lambda request: next(replies))
    assert http.get_json("https://x.org", {}) == {}
    assert 7 in waits


def test_long_limit_stops_without_waiting():
    http, waits = polite(lambda request: httpx.Response(429, headers={"Retry-After": "80000"}))
    with pytest.raises(LimitReached):
        http.get_json("https://x.org", {})
    assert max(waits) < 60


def test_busy_error_inside_a_good_reply_is_retried():
    replies = iter([{"error": {"code": "cirrussearch-too-busy-error"}}, {"query": {}}])
    http, _ = polite(lambda request: httpx.Response(200, json=next(replies)))
    assert http.get_json("https://x.org", {}) == {"query": {}}


@pytest.mark.parametrize(
    "reply",
    [
        httpx.Response(403, text="no"),
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json={"error": {"code": "badvalue"}}),
        httpx.Response(503),
    ],
)
def test_failures_are_reported(reply):
    http, _ = polite(lambda request: reply)
    with pytest.raises(SourceError):
        http.get_json("https://x.org", {})


# --- store -------------------------------------------------------------------


def test_repeat_adds_nothing_and_second_query_adds_only_a_sighting():
    store = Store(":memory:")
    assert store.save_page("s", "q", [record()], None) == 1
    assert store.save_page("s", "q", [record()], None) == 0
    assert store.save_page("s", "q2", [record(query="q2")], None) == 0
    [saved] = store.records()
    assert [s.query for s in saved.found_at] == ["q", "q2"]


def test_same_file_at_another_address_is_one_image():
    store = Store(":memory:")
    store.save_page("s", "q", [record(source_sha1="abc")], None)
    store.save_page("s", "q", [record("https://y.org/b.jpg", source_sha1="abc")], None)
    assert len(store.records()) == 1


def test_later_finds_fill_gaps_but_never_overwrite():
    store = Store(":memory:")
    store.save_page("s", "q", [record(title="First", status="approved")], None)
    known = Licence(name="CC0", status="known")
    store.save_page("s", "q", [record(title="Second", author="A", licence=known)], None)
    [saved] = store.records()
    assert (saved.title, saved.status) == ("First", "approved")
    assert (saved.author, saved.licence.name) == ("A", "CC0")


def test_tidy_rejects_unwanted_categories_and_reads_saved_dates():
    store = Store(":memory:")
    stamps = "Category:Registan on stamps"
    dated = record(date_taken_text="Taken on 5 July 2023")
    stamp = record("https://x.org/s.jpg", query=stamps)
    chosen = record("https://x.org/c.jpg", query=stamps, status="approved")
    store.save_page("s", "q", [dated, stamp, chosen], None)
    assert store.tidy(["stamps"]) == 1
    saved = {r.image_url[-5]: r for r in store.records()}
    assert (saved["a"].date_taken, saved["a"].status) == ("2023-07-05", "candidate")
    assert (saved["s"].status, saved["c"].status) == ("rejected", "approved")


# --- sources -----------------------------------------------------------------


def test_commons_record_and_non_photos_skipped():
    pages = [
        commons_file("a.jpg", Artist="<a href='#'>Azamat</a>", LicenseShortName="CC BY-SA 4.0"),
        commons_file("map.svg", mime="image/svg+xml"),
        {"title": "File:gone.jpg"},
    ]
    http, _ = polite(lambda r: httpx.Response(200, json={"query": {"pages": pages}}))
    _, [found], more = Commons(http, {}).page("Category:Registan", None, NOW)
    assert (found.author, found.title, found.description) == ("Azamat", "a.jpg", None)
    assert found.image_url == "https://upload.wikimedia.org/a.jpg"
    assert found.licence.status == "known"
    assert more is None


def test_commons_walks_subcategories_once_and_skips_excluded():
    tree = {"Category:A": ["Category:B", "Category:Bad"], "Category:B": ["Category:A"]}

    def handler(request):
        children = tree.get(request.url.params["cmtitle"], [])
        members = [{"title": title} for title in children]
        return httpx.Response(200, json={"query": {"categorymembers": members}})

    http, _ = polite(handler)
    settings = {
        "categories": ["Category:A"],
        "exclude_categories": ["Category:Bad"],
        "max_depth": 4,
        "queries": ["text"],
    }
    assert list(Commons(http, settings).queries()) == ["Category:A", "Category:B", "text"]


def test_openverse_record():
    reply = {"page_count": 2, "results": [openverse_item(1, creator=None)]}
    http, _ = polite(lambda request: httpx.Response(200, json=reply))
    _, [found], more = Openverse(http, {}).page("q", None, NOW)
    assert found.licence.name == "CC BY-NC-ND 2.0"
    assert found.licence.status == "restricted"
    assert (found.author, found.description) == (None, None)
    assert found.found_at[0].page_url == "https://www.flickr.com/1"
    assert more == {"page": 2}


# --- whole run ---------------------------------------------------------------


def test_run_survives_one_failing_source_and_resumes_after_a_limit(tmp_path, monkeypatch):
    settings = {
        "wikimedia_commons": {
            "enabled": True,
            "categories": [],
            "exclude_categories": [],
            "max_depth": 0,
            "queries": ["Registan"],
        },
        "openverse": {"enabled": True, "queries": ["registan"]},
    }
    (tmp_path / "sources.json").write_text(json.dumps(settings))
    allowance = {"openverse": 1}
    asked = []

    def handler(request):
        if request.url.host == "commons.wikimedia.org":
            return httpx.Response(403, text="blocked")
        number = int(request.url.params["page"])
        asked.append(number)
        if allowance["openverse"] == 0:
            return httpx.Response(429, headers={"Retry-After": "80000"})
        allowance["openverse"] -= 1
        return httpx.Response(200, json={"page_count": 2, "results": [openverse_item(number)]})

    real_client = httpx.Client
    monkeypatch.setattr(
        cli.httpx, "Client", lambda **k: real_client(transport=httpx.MockTransport(handler))
    )
    monkeypatch.setattr("registan_search.http.time.sleep", lambda seconds: None)
    monkeypatch.setattr(cli, "PoliteClient", lambda client: PoliteClient(client, pause=0))

    assert cli.main(["--data", str(tmp_path)]) == 1
    lines = (tmp_path / "candidates.jsonl").read_text().splitlines()
    assert len(lines) == 1

    allowance["openverse"] = 5
    cli.main(["--data", str(tmp_path), "--source", "openverse"])
    assert asked == [1, 2, 2]  # page 1 is not requested again
    lines = (tmp_path / "candidates.jsonl").read_text().splitlines()
    assert len(lines) == len({json.loads(line)["id"] for line in lines}) == 2

    cli.main(["--data", str(tmp_path), "--source", "openverse"])
    assert asked == [1, 2, 2]  # finished queries are skipped
