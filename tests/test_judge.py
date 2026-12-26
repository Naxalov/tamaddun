import json

import httpx
import pytest

from registan_search import judge_cli
from registan_search.http import LimitReached, PoliteClient, SourceError
from registan_search.judge import VERSION, Judge, JudgeError, source_text
from registan_search.judge_cli import is_doubtful, pick_sample, run, score
from registan_search.models import ImageRecord, Sighting, image_id
from registan_search.previews import fetch_previews, preview_path
from registan_search.store import Store

GOOD = {
    "reason": "Tigers above the arch.",
    "shows_registan": "yes",
    "confidence": 0.9,
    "kind": "photo",
    "building": "sher-dor",
    "view": "outside",
    "light": "day",
    "season": "unknown",
}


def record(number=1, query="Category:Registan", source="wikimedia_commons", **fields):
    url = f"https://x.org/{number}.jpg"
    seen = Sighting(
        source=source,
        page_url=f"https://commons.wikimedia.org/wiki/File:A_{number}.jpg",
        query=query,
        found_on="2026-12-26T12:00:00Z",
    )
    return ImageRecord(id=image_id(url), image_url=url, found_at=[seen], **fields)


def ollama(content, status=200, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(json.loads(request.content))
        return httpx.Response(status, json={"message": {"content": content}})

    return httpx.Client(transport=httpx.MockTransport(handler))


def web(handler):
    return PoliteClient(
        httpx.Client(transport=httpx.MockTransport(handler)), pause=0, sleep=lambda _: None
    )


def saved(tmp_path, *records):
    store = Store(tmp_path / "collection.db")
    store.save_page("s", "q", list(records), None)
    return store


def test_judge_sends_the_image_and_text_and_marks_the_answer():
    seen = []
    answer = Judge(ollama(json.dumps(GOOD), seen=seen), "m", gpu_layers=5).judge(
        record(title="Sher-Dor"), b"abc"
    )
    assert answer == GOOD | {"model": "m", "version": VERSION}
    message = seen[0]["messages"][1]
    assert message["images"] == ["YWJj"] and "Title: Sher-Dor" in message["content"]
    assert seen[0]["options"]["num_gpu"] == 5


@pytest.mark.parametrize("bad", ["", "not json", json.dumps(GOOD | {"confidence": 3})])
def test_unusable_answer_is_an_error_not_a_guess(bad):
    with pytest.raises(JudgeError):
        Judge(ollama(bad)).judge(record(), b"abc")


def test_source_text_leaves_out_empty_fields_and_search_words():
    text = source_text(record(query="Registan Samarkand", title="T"))
    assert text == "Title: T"


def test_run_saves_answers_keeps_status_and_reports_missing_previews(tmp_path):
    first, second = record(1), record(2)
    store = saved(tmp_path, first, second)
    preview_path(tmp_path, first).write_bytes(b"abc")
    no = json.dumps(GOOD | {"shows_registan": "no"})
    problems = run(Judge(ollama(no)), store, [first, second], tmp_path)
    after = {r.id: r for r in store.records()}
    assert problems == [f"{second.id}: no preview"]
    assert after[first.id].judgement["shows_registan"] == "no"
    assert after[first.id].status == "candidate"
    assert after[second.id].judgement is None


def test_one_failed_image_does_not_stop_the_run(tmp_path):
    first, second = record(1), record(2)
    store = saved(tmp_path, first, second)
    for item in (first, second):
        preview_path(tmp_path, item).write_bytes(b"abc")
    assert len(run(Judge(ollama("", status=500)), store, [first, second], tmp_path)) == 2


def test_a_new_search_keeps_the_judgement(tmp_path):
    store = saved(tmp_path, record())
    store.save_judgement(record().id, GOOD)
    store.save_page("s", "q2", [record(title="new")], None)
    assert store.records()[0].judgement == GOOD
    with pytest.raises(KeyError):
        store.save_judgement("img_missing", GOOD)


def test_sample_is_repeatable_unique_and_skips_rejected():
    records = [record(n) for n in range(60)]
    records += [record(n, query="Category:Gift shops") for n in range(100, 130)]
    records += [record(n, status="rejected") for n in range(200, 260)]
    sample = pick_sample(records, ["gift shops"], size=40, doubtful=10)
    assert sample == pick_sample(records, ["gift shops"], size=40, doubtful=10)
    ids = {row["id"] for row in sample}
    assert len(ids) == 40 and not ids & {r.id for r in records if r.status == "rejected"}
    by_id = {r.id: r for r in records}
    doubtful = [row for row in sample if row["group"] == "doubtful"]
    assert len(doubtful) == 10
    assert all(is_doubtful(by_id[row["id"]], ["gift shops"]) for row in doubtful)


def test_text_search_only_is_doubtful():
    assert is_doubtful(record(query="Registan Samarkand"), [])
    assert not is_doubtful(record(), ["gift shops"])


def test_score_counts_both_kinds_of_mistake():
    sample = [{"id": i, "group": "random" if i in "abc" else "doubtful"} for i in "abcdefg"]
    person = dict(a="yes", b="yes", c="no", d="no", e="unsure", f="yes")
    judge = {
        i: {"shows_registan": v, "reason": ""}
        for i, v in dict(a="yes", b="no", c="no", d="yes", e="yes", f="unsure", g="yes").items()
    }
    result = score(sample, person, judge)
    everything = result["all"]
    assert (everything["scored"], everything["right"]) == (5, 2)
    assert everything["registan_wrongly_called_no"] == 1
    assert (everything["off_topic"], everything["off_topic_caught"]) == (2, 1)
    assert everything["judge_unsure"] == 1
    assert everything["always_yes_share"] == 0.6
    assert (result["person_unsure"], result["not_compared"]) == (1, 1)
    assert {row["id"] for row in result["disagreements"]} == {"b", "d", "f"}


def test_score_without_answers_has_no_share():
    assert score([{"id": "a", "group": "random"}], {}, {})["all"]["right_share"] is None


def commons_and_image(request):
    if request.url.path == "/w/api.php":
        title = request.url.params["titles"]
        info = [{"thumburl": "https://upload.wikimedia.org/small.jpg"}]
        return httpx.Response(200, json={"query": {"pages": [{"title": title, "imageinfo": info}]}})
    return httpx.Response(200, content=b"img", headers={"Content-Type": "image/jpeg"})


def test_previews_use_the_small_commons_copy_and_are_fetched_once(tmp_path):
    asked = []

    def handler(request):
        asked.append(request.url.path)
        return commons_and_image(request)

    for _ in range(2):
        assert fetch_previews(web(handler), [record()], tmp_path) == []
    assert asked == ["/w/api.php", "/small.jpg"]
    assert preview_path(tmp_path, record()).read_bytes() == b"img"


def test_openverse_previews_come_from_openverse(tmp_path):
    asked = []

    def handler(request):
        asked.append(str(request.url))
        return commons_and_image(request)

    item = record(source="openverse/flickr", preview_url="https://api.openverse.org/v1/a/thumb/")
    assert fetch_previews(web(handler), [item], tmp_path) == []
    assert asked == ["https://api.openverse.org/v1/a/thumb/"]


def test_a_new_field_is_added_to_records_saved_before_it_existed(tmp_path):
    store = saved(tmp_path, record())
    with store.db:
        store.db.execute("UPDATE images SET record = json_remove(record, '$.preview_url')")
    store.save_page("s", "q2", [record(preview_url="https://p.org/1")], None)
    assert store.records()[0].preview_url == "https://p.org/1"


def test_a_page_instead_of_an_image_is_not_saved(tmp_path):
    def handler(request):
        return httpx.Response(200, text="<html>", headers={"Content-Type": "text/html"})

    item = record(source="openverse/flickr")
    assert "not an image" in fetch_previews(web(handler), [item], tmp_path)[0]
    assert not preview_path(tmp_path, item).exists()


def test_previews_stop_when_the_source_asks_for_a_long_wait(tmp_path):
    asked = []

    def handler(request):
        asked.append(1)
        return httpx.Response(429, headers={"Retry-After": "9999"})

    items = [record(n, source="openverse/flickr") for n in (1, 2)]
    assert len(fetch_previews(web(handler), items, tmp_path)) == 1
    assert len(asked) == 1


def test_client_errors_are_raised():
    with pytest.raises(LimitReached):
        web(lambda r: httpx.Response(429, headers={"Retry-After": "9999"})).get_image(
            "https://x.org"
        )
    with pytest.raises(SourceError):
        web(lambda r: httpx.Response(404)).get_image("https://x.org")


def test_score_command(tmp_path):
    store = saved(tmp_path, record())
    store.save_judgement(record().id, GOOD)
    store.close()
    check = tmp_path / "check"
    check.mkdir()
    (check / "sample.json").write_text(json.dumps([{"id": record().id, "group": "random"}]))
    (check / "answers.json").write_text(json.dumps({record().id: "yes"}))
    assert judge_cli.main(["score", "--data", str(tmp_path)]) == 0
    assert json.loads((check / "score.json").read_text())["all"]["right"] == 1
