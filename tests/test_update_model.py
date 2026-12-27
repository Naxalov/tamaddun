import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest

pycolmap = pytest.importorskip("pycolmap", reason="needs: uv sync --group 3d")
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import update_model as um  # noqa: E402
import viewer_3d  # noqa: E402


class FakeImage:
    has_pose, num_points3D = True, 500

    def __init__(self, name, place):
        self.name, self.place = name, np.array(place, float)

    def projection_center(self):
        return self.place


class FakeModel:
    def __init__(self, places):
        self.images = {i: FakeImage(f"a/{i}.jpg", p) for i, p in enumerate(places)}

    def num_reg_images(self):
        return len(self.images)

    def transform(self, move):
        for image in self.images.values():
            image.place = np.asarray(move * image.place)


PLACES = np.random.default_rng(1).uniform(-1, 1, (20, 3))


def test_starts_only_when_new_photos_have_settled():
    photos = {"a/1.jpg": 100.0, "a/2.jpg": 900.0}
    assert um.waiting(photos, {"seen": list(photos)}, 5000) == "no new photos"
    assert "still arriving" in um.waiting(photos, {"seen": ["a/1.jpg"]}, 1000)
    assert um.waiting(photos, {"seen": ["a/1.jpg"]}, 900 + um.QUIET) is None


def test_gives_up_on_the_same_photos_but_not_on_others():
    state = {"seen": [], "failed_with": ["a/1.jpg"], "tries": um.TRIES}
    assert "failed" in um.waiting({"a/1.jpg": 0}, state, 1e6)
    assert um.waiting({"a/1.jpg": 0, "a/2.jpg": 0}, state, 1e6) is None


def test_finds_pictures_in_any_folder_and_leaves_out_damaged_ones(tmp_path):
    from PIL import Image

    (tmp_path / "mine").mkdir()
    Image.new("RGB", (9, 9)).save(tmp_path / "mine/good.JPG", "JPEG")
    (tmp_path / "mine/bad.jpg").write_text("not a picture")
    (tmp_path / "mine/sources.jsonl").write_text("")
    names = list(um.find_photos(tmp_path))
    assert names == ["mine/bad.jpg", "mine/good.JPG"]
    assert um.readable(tmp_path, names) == ["mine/good.JPG"]


def test_every_new_photo_is_compared_once_with_every_other():
    old, new = [f"o{i}" for i in range(7)], [f"n{i}" for i in range(5)]
    found = [frozenset(p) for p in um.pairs(old, new, block=3)]
    assert len(found) == len(set(found)) == 5 * 7 + 5 * 4 / 2
    assert all(len(p) == 2 and p & set(new) for p in found)


def test_grown_model_is_moved_back_to_the_old_place():
    turned = PLACES @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]]) * 3 + 5
    after = FakeModel(turned)
    um.check_and_align(FakeModel(PLACES), after, 1.0)
    assert np.allclose([i.place for i in after.images.values()], PLACES, atol=1e-6)


def test_model_that_disagrees_is_refused():
    broken = PLACES.copy()
    broken[:8] = broken[:8][::-1] + 2
    with pytest.raises(um.Rejected):
        um.check_and_align(FakeModel(PLACES), FakeModel(broken), 1.0)
    with pytest.raises(um.Rejected, match="only 10 of 20"):
        um.check_and_align(FakeModel(PLACES), FakeModel(PLACES[:10]), 1.0)


@pytest.fixture
def small(tmp_path, monkeypatch):
    """A results folder with a model of 20 photos and one new photo; COLMAP is replaced."""
    import sqlite3

    from PIL import Image

    raw, out = tmp_path / "raw", tmp_path / "live"
    (raw / "a").mkdir(parents=True)
    (out / "model").mkdir(parents=True)
    Image.new("RGB", (9, 9)).save(raw / "a/new.jpg")
    os.utime(raw / "a/new.jpg")
    with sqlite3.connect(out / "database.db") as database:
        database.execute("CREATE TABLE images (name TEXT)")
    um.save(out / "frame.json", {"scale": 1.0})
    um.save(out / "state.json", {"seen": [], "placed": 20})
    monkeypatch.setattr(um, "KEEP_FREE", 0)
    monkeypatch.setattr(um, "QUIET", 0)
    monkeypatch.setattr(um, "match", lambda *a: None)
    return raw, out


def test_photo_that_does_not_fit_changes_nothing(small, monkeypatch):
    raw, out = small
    monkeypatch.setattr(um, "grow", lambda *a: FakeModel(PLACES))
    um.run(raw, out, out, 100)
    state = um.load(out / "state.json")
    assert state["seen"] == ["a/new.jpg"] and state["placed"] == 20
    assert "none of the 1" in state["result"] and not (out / "current").exists()


def test_crash_is_tried_again_a_limited_number_of_times(small, monkeypatch):
    raw, out = small
    calls = []

    def crash(*a):
        calls.append(1)
        raise RuntimeError("graphics card is busy")

    monkeypatch.setattr(um, "grow", crash)
    for _ in range(um.TRIES):
        with pytest.raises(RuntimeError):
            um.run(raw, out, out, 100)
    um.run(raw, out, out, 100)
    assert len(calls) == um.TRIES
    assert um.load(out / "state.json")["seen"] == []


def write_ply(path, xyz):
    kind = np.dtype([(k, "<f4") for k in "xyz"] + [(k, "u1") for k in "rgb"])
    rows = np.zeros(len(xyz), kind)
    rows["x"], rows["y"], rows["z"] = xyz.T
    rows["r"] = 200
    path.write_bytes(b"ply\nend_header\n" + rows.tobytes())


def test_viewer_page_holds_the_points_and_the_credits(tmp_path):
    raw = tmp_path / "raw/web"
    raw.mkdir(parents=True)
    row = {
        "id": "x",
        "title": "</script><b>Gate</b>",
        "author": "<a>Ann</a>",
        "licence": {"name": "CC BY 4.0"},
        "found_at": [{"page_url": "https://example.org/x"}],
    }
    (raw / "sources.jsonl").write_text(json.dumps(row) + "\n")
    sources = viewer_3d.credits(["web/x.jpg", "mine/y.jpg"], tmp_path / "raw")
    assert sources[1] == ["Gate", "Ann", "CC BY 4.0", "https://example.org/x"]
    assert sources[0][0] == "y.jpg" and sources[0][3] == ""

    write_ply(tmp_path / "p.ply", np.r_[PLACES.repeat(100, 0), [[900, 0, 0]]])
    frame = {"middle": [0, 0, 0], "axes": np.eye(3).tolist(), "scale": 1}
    out = tmp_path / "v.html"
    shown = viewer_3d.write_viewer(tmp_path / "p.ply", out, frame, sources, "28 Dec 2026")
    page = out.read_text()
    assert shown == 2000  # the far-away dot is left out
    assert "@@" not in page and re.search(r'"n": ?2000', page)


def test_empty_point_file_is_refused(tmp_path):
    write_ply(tmp_path / "p.ply", np.empty((0, 3)))
    with pytest.raises(ValueError, match="no points"):
        viewer_3d.write_viewer(tmp_path / "p.ply", tmp_path / "v.html", {}, [], "")


def test_restarts_are_not_counted_as_failures(small, monkeypatch):
    raw, out = small

    class PowerCut(BaseException):
        pass

    def cut(*a):
        raise PowerCut

    monkeypatch.setattr(um, "grow", cut)
    for _ in range(um.TRIES + 1):
        with pytest.raises(PowerCut):
            um.run(raw, out, out, 100)
    monkeypatch.setattr(um, "grow", lambda *a: FakeModel(PLACES))
    um.run(raw, out, out, 100)
    assert um.load(out / "state.json")["tries"] == 0
