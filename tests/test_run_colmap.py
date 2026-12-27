import sys
from pathlib import Path

import pytest

pytest.importorskip("pycolmap", reason="needs: uv sync --group 3d")
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from run_colmap import build  # noqa: E402


def make_photos(folder: Path, texture: bool = False, count: int = 3) -> Path:
    from PIL import Image

    folder.mkdir()
    for i in range(count):
        image = Image.effect_noise((200, 150), 90) if texture else Image.new("L", (200, 150), 128)
        image.convert("RGB").save(folder / f"{i}.png")
    return folder


def test_too_few_photos_is_refused(tmp_path):
    with pytest.raises(ValueError, match="at least 3 photos, found 2"):
        build(make_photos(tmp_path / "in", count=2), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_existing_results_are_not_overwritten(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "sparse.ply").write_text("earlier result")
    with pytest.raises(ValueError, match="not empty"):
        build(make_photos(tmp_path / "in"), out)
    assert (out / "sparse.ply").read_text() == "earlier result"


def test_unrelated_pictures_give_no_model(tmp_path):
    out = tmp_path / "out"
    assert build(make_photos(tmp_path / "in", texture=True), out) == 0
    assert not (out / "sparse.ply").exists()
