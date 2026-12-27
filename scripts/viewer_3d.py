"""Turn a dense point cloud into one HTML page that shows it in 3D."""

import base64
import html
import json
import re
from pathlib import Path

import numpy as np

TEMPLATE = Path(__file__).with_name("viewer_3d.html")
MOST_POINTS = 2_000_000  # about 24 MB


def front_frame(model) -> dict:
    """Axes that put the front of the building upright and facing the viewer, about 1 wide."""
    points = [p for p in model.points3D.values() if p.track.length() >= 3 and p.error < 2]
    xyz = np.array([p.xyz for p in points])
    placed = [i for i in model.images.values() if i.has_pose]
    turns = np.array([i.cam_from_world().rotation.matrix() for i in placed])
    centres = np.array([i.projection_center() for i in placed])
    # People hold cameras level, so "up" is the direction every camera's x axis avoids.
    up = np.linalg.eigh(np.einsum("ni,nj->ij", turns[:, 0], turns[:, 0]))[1][:, 0]
    if up @ turns[:, 1].mean(0) > 0:
        up = -up
    middle = np.median(xyz, 0)
    away = np.linalg.norm(xyz - middle, axis=1)
    near = xyz[away < np.percentile(away, 90)] - middle
    flat = near - np.outer(near @ up, up)
    x = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]
    z = np.cross(x, up)
    if (centres - middle).mean(0) @ z < 0:
        x, z = -x, -z
    axes = np.stack([x, up, z])
    width = np.ptp(np.percentile((near @ axes.T)[:, 0], [1, 99]))
    return {"middle": middle.tolist(), "axes": axes.tolist(), "scale": float(1 / width)}


def read_ply(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Read the xyz + rgb point files that COLMAP writes."""
    data = path.read_bytes()
    start = data.index(b"end_header\n") + len(b"end_header\n")
    kind = np.dtype([(k, "<f4") for k in "xyz"] + [(k, "u1") for k in "rgb"])
    rows = np.frombuffer(data, kind, offset=start)
    return np.c_[rows["x"], rows["y"], rows["z"]], np.c_[rows["r"], rows["g"], rows["b"]]


def credits(names: list[str], raw: Path) -> list[list[str]]:
    """Title, author, licence and web page for every photo in the model."""

    def clean(text: str | None) -> str:
        return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", text or ""))).strip()

    known = {}
    for path in raw.glob("*/sources.jsonl"):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            known[f"{path.parent.name}/{row['id']}"] = row
    result = []
    for name in sorted(names):
        row = known.get(name.rsplit(".", 1)[0], {})
        page = (row.get("found_at") or [{}])[0].get("page_url", "")
        result.append(
            [
                clean(row.get("title")) or Path(name).name,
                clean(row.get("author")) or "author not recorded",
                clean((row.get("licence") or {}).get("name")) or "licence not recorded",
                page if page.startswith("https://") else "",
            ]
        )
    return result


def write_viewer(ply: Path, out: Path, frame: dict, sources: list, updated: str) -> int:
    """Return how many points the page shows."""
    xyz, colours = read_ply(ply)
    if not len(xyz):
        raise ValueError(f"{ply} has no points")
    xyz = (xyz - np.array(frame["middle"])) @ np.array(frame["axes"]).T * frame["scale"]
    low, high = np.percentile(xyz, [0.1, 99.9], axis=0)  # leave out far-away stray dots
    room = 0.1 * (high - low)
    keep = np.flatnonzero(((xyz >= low - room) & (xyz <= high + room)).all(1))
    if len(keep) > MOST_POINTS:
        keep = np.random.default_rng(0).choice(keep, MOST_POINTS, replace=False)
    xyz, colours = xyz[keep], colours[keep]
    low, size = xyz.min(0), np.maximum(np.ptp(xyz, 0), 1e-9)
    small = np.round((xyz - low) / size * 65535).astype("<u2")
    facts = dict(n=len(xyz), lo=low.tolist(), size=size.tolist(), src=sources, updated=updated)
    page = TEMPLATE.read_text()
    for mark, value in (
        ("@@META@@", json.dumps(facts, ensure_ascii=False).replace("</", "<\\/")),
        ("@@POS@@", base64.b64encode(small.tobytes()).decode()),
        ("@@COL@@", base64.b64encode(colours.tobytes()).decode()),
    ):
        page = page.replace(mark, value)
    out.write_text(page)
    return len(xyz)
