import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import publish_viewer as pv  # noqa: E402


def test_only_the_page_is_published(tmp_path):
    (tmp_path / "v.html").write_text("page")
    (tmp_path / "site").mkdir()
    (tmp_path / "site/old.txt").write_text("from last time")
    pv.prepare(tmp_path / "v.html", tmp_path / "site")
    assert sorted(p.name for p in (tmp_path / "site").iterdir()) == ["_headers", "index.html"]


def test_missing_or_too_large_page_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="no viewer"):
        pv.prepare(tmp_path / "v.html", tmp_path / "site")
    (tmp_path / "v.html").write_text("page")
    monkeypatch.setattr(pv, "LARGEST", 3)
    with pytest.raises(ValueError, match="allows"):
        pv.prepare(tmp_path / "v.html", tmp_path / "site")
    assert not (tmp_path / "site").exists()
