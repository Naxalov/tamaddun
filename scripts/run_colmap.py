"""Build a 3D point model from a folder of photos with COLMAP.

uv run --group 3d python scripts/run_colmap.py <photo folder> <new output folder>

Writes sparse.ply (camera positions are in sparse/<n>/) and, with --dense, dense.ply.
--dense needs an NVIDIA graphics card and is the slow part: 22 pictures at --size 800 took
about 3 minutes. A smaller --size is faster but shows less detail.
--one-camera is for photos all taken with the same lens.
"""

import argparse
import sys
import time
from pathlib import Path

import pycolmap

PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def build(
    photos: Path, out: Path, dense: bool = False, one_camera: bool = False, size: int = 2000
) -> int:
    """Return how many photos were placed in the largest model."""
    names = sorted(p.name for p in photos.iterdir() if p.suffix.lower() in PHOTO_TYPES)
    if len(names) < 3:
        raise ValueError(f"{photos}: need at least 3 photos, found {len(names)}")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out}: folder is not empty, choose a new one")
    if dense and not pycolmap.has_cuda:
        raise ValueError("--dense needs an NVIDIA graphics card")
    out.mkdir(parents=True, exist_ok=True)
    database, start = out / "database.db", time.time()

    mode = pycolmap.CameraMode.SINGLE if one_camera else pycolmap.CameraMode.AUTO
    pycolmap.extract_features(database, photos, image_names=names, camera_mode=mode)
    pycolmap.match_exhaustive(database)
    sparse = out / "sparse"
    sparse.mkdir()
    models = pycolmap.incremental_mapping(database, photos, sparse)
    if not models:
        print(f"No model: none of the {len(names)} photos could be joined.")
        return 0

    for number, model in sorted(models.items(), key=lambda m: -m[1].num_reg_images()):
        print(
            f"model {number}: {model.num_reg_images()} of {len(names)} photos placed, "
            f"{model.num_points3D()} points, "
            f"error {model.compute_mean_reprojection_error():.2f} px",
            flush=True,
        )
    number, best = max(models.items(), key=lambda m: m[1].num_reg_images())
    best.export_PLY(out / "sparse.ply")

    if dense:
        work = out / "dense"
        pycolmap.undistort_images(work, sparse / str(number), photos)
        options = pycolmap.PatchMatchOptions(max_image_size=size)
        pycolmap.patch_match_stereo(work, options=options)
        fused = work / "fused"
        fused.mkdir()
        cloud = pycolmap.stereo_fusion(fused, work)
        cloud.export_PLY(out / "dense.ply")
        print(f"dense model: {cloud.num_points3D()} points")
    print(f"finished in {time.time() - start:.0f} s: {out}")
    return best.num_reg_images()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a 3D point model from photos.")
    parser.add_argument("photos", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--dense", action="store_true")
    parser.add_argument("--one-camera", action="store_true")
    parser.add_argument("--size", type=int, default=2000, help="longest side for --dense")
    args = parser.parse_args()
    try:
        placed = build(args.photos, args.out, args.dense, args.one_camera, args.size)
    except (ValueError, OSError) as error:
        sys.exit(f"Error: {error}")
    sys.exit(0 if placed else 1)


if __name__ == "__main__":
    main()
