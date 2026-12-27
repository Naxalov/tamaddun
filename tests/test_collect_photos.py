import hashlib
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import collect_photos as c  # noqa: E402

from registan_search.models import ImageRecord, Licence, Sighting, image_id  # noqa: E402

DATA = b"x" * 100


class Clock:
    def __init__(self):
        self.time = 1000.0

    def now(self):
        return self.time

    def sleep(self, seconds):
        self.time += seconds


def record(name):
    url = f"https://x.org/{name}.jpg"
    seen = Sighting(source="s", page_url="https://x.org/p", query="q", found_on="now")
    return ImageRecord(
        id=image_id(url),
        image_url=url,
        source_sha1=hashlib.sha1(DATA).hexdigest(),
        licence=Licence(status="known"),
        found_at=[seen],
    )


def run(tmp_path, handler, names="ab", clock=None, state=None):
    clock = clock or Clock()
    state = state or c.State(tmp_path / "state.json")
    client = httpx.Client(transport=httpx.MockTransport(handler))
    records, folder = [record(n) for n in names], tmp_path / "photos"
    c.collect(records, folder, 10**6, state, client, clock.sleep, clock.now)
    return state, clock, len(list(folder.glob("*.jpg")))


def photo():
    return httpx.Response(200, content=DATA, headers={"Content-Type": "image/jpeg"})


def test_long_internet_loss_is_waited_out(tmp_path):
    clock = Clock()

    def handler(request):
        if clock.time < 1000 + 6 * 3600:
            raise httpx.ConnectError("no internet")
        return photo()

    state, clock, saved = run(tmp_path, handler, clock=clock)
    assert saved == 2 and state.get("problems", None) == {"photos": []}
    assert clock.time < 1000 + 6 * 3600 + 900  # noticed soon after it came back


def test_requested_break_is_kept_and_pace_slows(tmp_path):
    asked = []

    def handler(request):
        asked.append(clock.time)
        return httpx.Response(429, headers={"Retry-After": "600"}) if len(asked) == 1 else photo()

    clock = Clock()
    state, clock, saved = run(tmp_path, handler, clock=clock)
    assert saved == 2 and state.get("pause", 0) == c.FIRST_PAUSE + 10
    assert asked[1] - asked[0] >= 600


def test_break_is_kept_after_a_restart(tmp_path):
    c.State(tmp_path / "state.json").set(not_before=5000.0)
    asked = []

    def handler(request):
        asked.append(clock.time)
        return photo()

    clock = Clock()
    run(tmp_path, handler, clock=clock)  # a new State, as after a reboot
    assert asked[0] >= 5000


def test_continues_after_a_crash_without_asking_again(tmp_path):
    def crash(request):
        if "b.jpg" in str(request.url):
            raise KeyboardInterrupt
        return photo()

    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, crash)
    asked = []

    def handler(request):
        asked.append(str(request.url))
        return photo()

    assert run(tmp_path, handler)[2] == 2
    assert asked == ["https://x.org/b.jpg"]


def test_a_missing_photo_does_not_stop_the_others(tmp_path):
    def handler(request):
        return httpx.Response(404) if "a.jpg" in str(request.url) else photo()

    state, _, saved = run(tmp_path, handler)
    assert saved == 1 and len(state.get("problems", {})["photos"]) == 1


def test_damaged_state_file_is_ignored(tmp_path):
    (tmp_path / "state.json").write_text('{"pau')
    assert c.State(tmp_path / "state.json").get("pause", 30) == 30


def test_model_is_built_once_and_only_kept_when_complete(tmp_path):
    state, out = c.State(tmp_path / "state.json"), tmp_path / "out" / "model"
    codes = [1, 0]

    def colmap(command, timeout):
        assert not Path(command[-1]).exists()  # leftovers of the failed try are gone
        Path(command[-1]).mkdir()
        return subprocess.CompletedProcess(command, codes.pop(0))

    assert not c.build_model(tmp_path, out, state, colmap)  # disk not connected
    out.parent.mkdir()
    assert not c.build_model(tmp_path, out, state, colmap) and not out.exists()
    assert c.build_model(tmp_path, out, state, colmap) and out.exists()
    assert c.build_model(tmp_path, out, state, colmap) and codes == []
    assert json.loads((tmp_path / "state.json").read_text())["model_tries"] == 2
