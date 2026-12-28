"""Add new photos to the 3D model and refresh the points and the viewer page.

.venv/bin/python scripts/update_model.py            check once; update if new photos are ready
.venv/bin/python scripts/update_model.py --now      do not wait for the photos to stop arriving
.venv/bin/python scripts/update_model.py --status   show the last result

A timer runs it every 10 minutes (registan-model.timer). New photos are any pictures in
data/raw/<any folder>/. The current model grows; it is replaced only when the new one is ready
and still agrees with it. Safe to stop at any moment: the next run continues.
"""

import argparse
import fcntl
import json
import os
import shutil
import sqlite3
import sys
import time
from collections.abc import Iterator
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
import pycolmap
from viewer_3d import credits, front_frame, write_viewer

RAW, OUT = Path("data/raw"), Path("data/outputs/live")
SEED = Path("data/outputs/sher-dor-202")  # the first model, built by collect_photos.py
SEED_PHOTOS = "sher-dor"  # its photos are in data/raw/<this>/
PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
QUIET = 600  # seconds without a new photo before starting
TRIES = 3  # failed runs with the same photos before waiting for other photos
INTERRUPTED = 0.25  # a run that was cut off, such as by a restart, counts as a quarter of a try
KEEP_VERSIONS = 3
KEEP_FREE = 60e9  # bytes always left on the results disk
FEWEST_POINTS = 100  # a photo with fewer is too uncertain for the dense step
QUICK_SHARE = 0.1  # up to this share of new photos, keep the earlier photos fixed
STAY = 0.8  # share of well placed photos that must keep their position; a few were wrong before
LARGEST_MOVE = 0.05  # allowed movement of known photos, in widths of the building's front
CACHE = 8  # GB of photos and depths held in memory; COLMAP's own 32 is more than the run may use
THREADS = max(1, (os.cpu_count() or 2) - 6)  # the PC is shared


class Rejected(Exception):
    """The new model does not agree with the current one."""


def save(path: Path, data: dict) -> None:
    draft = path.with_name(path.name + ".part")
    draft.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    draft.replace(path)


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {}


def find_photos(raw: Path) -> dict[str, float]:
    """Every picture in data/raw/<folder>/, with the time it arrived."""
    return {
        f"{p.parent.name}/{p.name}": max(p.stat().st_mtime, p.stat().st_ctime)
        for p in sorted(raw.glob("*/*"))
        if p.suffix.lower() in PHOTO_TYPES and p.is_file()
    }


def waiting(photos: dict[str, float], state: dict, now: float) -> str | None:
    """Why not to start now, or None to start."""
    new = sorted(set(photos) - set(state.get("seen", [])))
    if not new:
        return "no new photos"
    if state.get("failed_with") == new and state.get("tries", 0) >= TRIES:
        return f"failed {TRIES} times with these {len(new)} photos; waiting for other photos"
    if (age := now - max(photos[n] for n in new)) < QUIET:
        return f"{len(new)} new photos, still arriving (last one {age:.0f} s ago)"
    return None


def readable(raw: Path, names: list[str]) -> list[str]:
    """Leave out damaged files, so that one cannot stop the update."""
    from PIL import Image

    good = []
    for name in names:
        try:
            with Image.open(raw / name) as picture:
                picture.verify()
            good.append(name)
        except (OSError, SyntaxError, ValueError) as error:
            print(f"left out {name}: {error}", flush=True)
    return good


def start_from_seed(seed: Path, folder: str, out: Path) -> None:
    """Take over the first model, with photo names that include their folder."""
    models = [pycolmap.Reconstruction(p) for p in sorted((seed / "sparse").glob("[0-9]*"))]
    if not models:
        raise ValueError(f"{seed}: no first model there; run scripts/run_colmap.py first")
    model = max(models, key=lambda m: m.num_reg_images())
    save(out / "frame.json", front_frame(model))
    for image in model.images.values():
        image.name = f"{folder}/{image.name}"
    draft = out / "database.part"
    shutil.copyfile(seed / "database.db", draft)
    with sqlite3.connect(draft) as database:
        database.execute("UPDATE images SET name = ? || '/' || name", (folder,))
        names = [row[0] for row in database.execute("SELECT name FROM images")]
    database.close()
    replace_model(model, out / "model")
    draft.replace(out / "database.db")
    save(out / "state.json", {"seen": sorted(names), "placed": model.num_reg_images()})


def replace_model(model, folder: Path) -> None:
    draft = folder.with_name(folder.name + ".part")
    shutil.rmtree(draft, ignore_errors=True)
    draft.mkdir()
    model.write(draft)
    shutil.rmtree(folder, ignore_errors=True)
    draft.rename(folder)


def pairs(old: list[str], new: list[str], block: int = 60) -> Iterator[tuple[str, str]]:
    """Each new photo with every other photo, in blocks so that few are read twice."""
    names, fresh = [*old, *new], set(new)
    blocks = [names[i : i + block] for i in range(0, len(names), block)]
    for a, b in combinations_with_replacement(blocks, 2):
        for i, first in enumerate(a):
            for second in a[i + 1 :] if a is b else b:
                if first in fresh or second in fresh:
                    yield first, second


def match(raw: Path, out: Path, old: list[str], new: list[str]) -> None:
    """Photos and pairs that are already in the database are skipped."""
    database = out / "database.db"
    extraction = pycolmap.FeatureExtractionOptions(num_threads=THREADS)
    pycolmap.extract_features(database, raw, image_names=new, extraction_options=extraction)
    listing = out / "pairs.txt"
    with listing.open("w") as file:
        file.writelines(f"{a} {b}\n" for a, b in pairs(old, new))
    pycolmap.match_image_pairs(
        database,
        pycolmap.FeatureMatchingOptions(num_threads=THREADS),
        pycolmap.ImportedPairingOptions(match_list_path=listing),
    )
    listing.unlink()


def centres(model, fewest: int = 0) -> dict[str, np.ndarray]:
    """Where each photo was taken, for photos with at least this many points."""
    return {
        i.name: i.projection_center()
        for i in model.images.values()
        if i.has_pose and i.num_points3D >= fewest
    }


def check_and_align(before, after, front_width: float) -> None:
    """Bring the new model to the place and size of the old one, or refuse it."""
    # Weakly placed photos may drop out or move; that is an improvement.
    old, new = centres(before, FEWEST_POINTS), centres(after)
    shared = sorted(old.keys() & new.keys())
    if len(shared) < max(3, STAY * len(old)):
        raise Rejected(f"only {len(shared)} of {len(old)} well placed photos stayed")
    a, b = np.array([new[n] for n in shared]), np.array([old[n] for n in shared])
    if np.abs(a - b).max() < 1e-9 * front_width:
        return  # the earlier photos were kept fixed
    options = pycolmap.RANSACOptions(max_error=LARGEST_MOVE * front_width)
    found = pycolmap.estimate_sim3d_robust(a, b, options)
    if found is None:
        raise Rejected("the earlier photos no longer have the same positions")
    move = found["tgt_from_src"] if isinstance(found, dict) else found
    after.transform(move)
    moved = centres(after)
    steps = np.array([np.linalg.norm(moved[n] - old[n]) for n in shared]) / front_width
    if (steps < LARGEST_MOVE).mean() < STAY:
        raise Rejected(
            f"earlier photos moved too far (half of them more than {np.median(steps):.2f})"
        )


def grow(raw: Path, out: Path, quick: bool, front_width: float):
    """Place more photos around the current model."""
    before = pycolmap.Reconstruction(out / "model")
    options = pycolmap.IncrementalPipelineOptions(num_threads=THREADS, multiple_models=False)
    if quick:
        options.fix_existing_frames = True
        options.constant_cameras = set(before.cameras)
    folder = out / "growing"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    models = pycolmap.incremental_mapping(
        out / "database.db", raw, folder, options, input_path=out / "model"
    )
    shutil.rmtree(folder)
    if not models:
        raise Rejected("COLMAP returned no model")
    after = max(models.values(), key=lambda m: m.num_reg_images())
    check_and_align(before, after, front_width)
    return after


def fill(raw: Path, out: Path, size: int) -> None:
    """Work out the depth of every photo and join them into dense.ply. Finished photos are kept."""
    work, sure = out / "dense", out / "dense-model"
    model = pycolmap.Reconstruction(out / "next")
    for image in [i for i in model.images.values() if i.has_pose]:
        if image.num_points3D < FEWEST_POINTS:
            model.deregister_frame(image.frame_id)
    replace_model(model, sure)
    for kind in ("depth_maps", "normal_maps"):  # the last one may be half-written
        maps = sorted(work.glob(f"stereo/{kind}/*/*.bin"), key=lambda p: p.stat().st_mtime)
        for path in maps[-1:]:
            path.unlink()
    pycolmap.undistort_images(
        work,
        sure,
        raw,
        undistort_options=pycolmap.UndistortCameraOptions(max_image_size=size),
        num_threads=THREADS,
    )
    options = pycolmap.PatchMatchOptions(max_image_size=size, gpu_index="0", cache_size=CACHE)
    pycolmap.patch_match_stereo(work, options=options)
    fused = out / "fused"
    fused.mkdir(exist_ok=True)
    many = model.num_reg_images() > 300  # more would not fit in memory at once
    options = pycolmap.StereoFusionOptions(num_threads=THREADS, use_cache=many, cache_size=CACHE)
    cloud = pycolmap.stereo_fusion(fused, work, options=options)
    if not cloud.num_points3D():
        raise ValueError("the dense step gave no points")
    cloud.export_PLY(out / "dense.part.ply")
    shutil.rmtree(fused)


def publish(raw: Path, out: Path, facts: dict) -> int:
    """Save a dated version, then make it the current one."""
    model = pycolmap.Reconstruction(out / "next")
    stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
    draft = out / "version.part"
    shutil.rmtree(draft, ignore_errors=True)
    draft.mkdir()
    shutil.copytree(out / "next", draft / "sparse")
    os.replace(out / "dense.part.ply", draft / "dense.ply")
    used = list(centres(pycolmap.Reconstruction(out / "dense-model")))
    shown = write_viewer(
        draft / "dense.ply",
        draft / "viewer-3d.html",
        json.loads((out / "frame.json").read_text()),
        credits(used, raw),
        time.strftime("%d %b %Y"),
    )
    save(draft / "report.json", {**facts, "points": shown, "photos_used": len(used)})
    (out / "versions").mkdir(exist_ok=True)
    draft.rename(out / "versions" / stamp)
    link = out / "current.part"
    link.unlink(missing_ok=True)
    link.symlink_to(Path("versions") / stamp)
    link.replace(out / "current")
    replace_model(model, out / "model")
    shutil.rmtree(out / "next")
    for old in sorted((out / "versions").iterdir())[:-KEEP_VERSIONS]:
        shutil.rmtree(old)
    return shown


def update(raw: Path, out: Path, state: dict, names: list[str], size: int) -> str:
    """One full update. Returns the result in words."""

    def step(words: str) -> None:
        state["doing"] = words
        save(out / "state.json", state)
        print(f"{time.strftime('%H:%M:%S')} {words}", flush=True)

    started = time.time()
    seen = set(state["seen"])
    new = sorted(set(names) - seen)
    before = state["placed"]
    if not (out / "next").exists():
        step(f"matching {len(new)} new photos")
        good = readable(raw, new)
        with sqlite3.connect(out / "database.db") as database:
            known = {row[0] for row in database.execute("SELECT name FROM images")}
        database.close()
        if good:
            match(raw, out, sorted(known - set(good)), good)
        width = 1 / load(out / "frame.json")["scale"]
        # Without earlier depth maps there is nothing to keep, so everything may move.
        quick = (out / "dense").exists() and len(good) <= QUICK_SHARE * before
        step("placing photos")
        try:
            model = grow(raw, out, quick, width)
        except Rejected as reason:
            state["seen"] = sorted(seen | set(new))
            return f"kept the earlier model: {reason}"
        if model.num_reg_images() <= before:
            state["seen"] = sorted(seen | set(new))
            return f"none of the {len(new)} new photos could be placed"
        if not quick:
            shutil.rmtree(out / "dense", ignore_errors=True)
        state["next_photos"] = new
        save(out / "state.json", state)
        replace_model(model, out / "next")
    new = state["next_photos"]  # photos that came after an interruption wait for the next run
    placed = pycolmap.Reconstruction(out / "next").num_reg_images()
    step(f"filling in the points of {placed} photos")
    fill(raw, out, size)
    step("making the viewer page")
    facts = {"photos_placed": placed, "photos_before": before, "photos_tried": len(seen | set(new))}
    points = publish(raw, out, facts)
    state.update(seen=sorted(seen | set(new)), placed=placed)
    minutes = (time.time() - started) / 60
    return f"{before} -> {placed} photos placed, {points:,} points, {minutes:.0f} minutes"


def run(raw: Path, out: Path, seed: Path, size: int, now: bool = False) -> None:
    if not out.parent.is_dir():
        raise ValueError("the disk for 3D results is not connected")
    if not (out / "database.db").exists():
        if not seed.exists():
            print("waiting for the first model")
            return
        out.mkdir(exist_ok=True)
        start_from_seed(seed, SEED_PHOTOS, out)
    state = load(out / "state.json")
    photos = find_photos(raw)
    reason = None if now else waiting(photos, state, time.time())
    if reason and not (out / "next").exists():
        print(reason)
        return
    if shutil.disk_usage(out).free < KEEP_FREE:
        raise ValueError(f"less than {KEEP_FREE / 1e9:.0f} GB free on the results disk")
    new = sorted(set(photos) - set(state["seen"]))
    if not new and not (out / "next").exists():
        print("no new photos")
        return
    tries = state.get("tries", 0) if state.get("failed_with") == new else 0
    if tries >= TRIES and not now:
        print(f"failed {TRIES} times; waiting for other photos")
        return
    state.update(failed_with=new, tries=tries + INTERRUPTED)
    try:
        result = update(raw, out, state, list(photos), size)
    except Exception as error:
        state.update(tries=tries + 1, doing=f"stopped by a problem: {error}")
        save(out / "state.json", state)
        raise
    state.update(doing="waiting for new photos", failed_with=None, tries=0, result=result)
    state["finished"] = time.strftime("%d %b %H:%M")
    save(out / "state.json", state)
    print(result, flush=True)


def report(raw: Path, out: Path) -> str:
    state = load(out / "state.json")
    if not state:
        return "not started"
    lines = [
        f"now       {state.get('doing', 'waiting for new photos')}",
        f"photos    {state['placed']} in the model, {len(state['seen'])} tried",
        f"new       {waiting(find_photos(raw), state, time.time()) or 'ready for the next run'}",
    ]
    if "result" in state:
        lines.append(f"last      {state['finished']}: {state['result']}")
    if (out / "current").exists():
        lines.append(f"viewer    {out / 'current' / 'viewer-3d.html'}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update the 3D model with new photos.")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--now", action="store_true", help="do not wait for photos to settle")
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seed", type=Path, default=SEED)
    parser.add_argument("--size", type=int, default=1600, help="longest side for the dense step")
    args = parser.parse_args()
    if args.status:
        print(report(args.raw, args.out))
        return
    args.raw.mkdir(parents=True, exist_ok=True)
    with (args.raw / "model.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Already running.")
        try:
            run(args.raw, args.out, args.seed, args.size, args.now)
        except (ValueError, OSError, RuntimeError, sqlite3.Error) as error:
            sys.exit(f"Error: {error}")  # the timer tries again


if __name__ == "__main__":
    main()
