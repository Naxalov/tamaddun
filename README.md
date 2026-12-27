# Registan 3D: Computer Vision-Based 3D Reconstruction

A computer vision and photogrammetry pipeline for building high-fidelity, georeferenced 3D digital reconstructions of historic Central Asian architecture—starting with **Registan Square** in Samarkand and designed to scale to **Gur-e-Amir**, **Bukhara**, and beyond.

The system transforms unstructured visual data from public web sources, social media streams, and controlled mobile captures into dense point clouds and textured 3D meshes.

---

## Pipeline Architecture

### 1. Multi-Source Data Acquisition
Data is collected across three progressive tiers to maximize coverage, viewing angles, and geometric detail:
- **Public Web Sources:** Automated collection of publicly available photographs (Google Images, Wikimedia, open archives) for broad architectural coverage.
- **Social Media Mining:** Extraction of user-generated **images** followed by **videos** from Instagram, Telegram, and YouTube to capture diverse lighting, viewpoints, and hard-to-reach angles.
- **Controlled Field Capture:** Targeted on-site acquisition using a **custom-built mobile app** designed to capture high-resolution, overlapping image sequences with consistent exposure and optional GPS/IMU metadata.

### 2. Data Structuring & Preprocessing
- **Video Frame Extraction:** Sampling sharp, non-redundant keyframes from social media and mobile videos while filtering out motion blur.
- **Dataset Organization:** Grouping imagery by capture source, camera intrinsics, and spatial/temporal order to optimize matching strategies.

### 3. Feature Extraction & Matching
- **Keypoint Detection:** Extract scale- and rotation-invariant keypoints and descriptors per image using classical algorithms (**SIFT**) or learned features (**ALIKED**, **LoMa**) for robustness across varying cameras and lighting.
- **Pair Selection:**
  - `Exhaustive`: Compares every image pair; best for small datasets (< ~500 photos).
  - `Sequential`: Matches neighboring frames; ideal for video frames and ordered walk-around paths.
  - `Vocabulary Tree / Spatial`: Uses visual bag-of-words or GPS priors for large, unordered internet collections.
- **Geometric Verification:** Filter false descriptor matches using **RANSAC** to estimate fundamental or homography matrices between image pairs.

### 4. Structure from Motion (SfM) — Sparse Reconstruction
- **Initialization & Incremental Registration:** Select a well-conditioned initial image pair, triangulate initial 3D points, and iteratively register new cameras via **Perspective-n-Point (PnP)**.
- **Bundle Adjustment:** Jointly optimize 3D point coordinates, camera poses (extrinsics), and lens distortion parameters to minimize global reprojection error.
- **Output:** Estimated camera poses and a **sparse 3D point cloud** (up to an arbitrary scale unless GPS or ground control points are supplied).

### 5. Multi-View Stereo (MVS) — Dense Reconstruction
- **Image Undistortion:** Remove radial and tangential lens distortion using the refined camera parameters from SfM.
- **Depth & Normal Estimation:** Compute per-pixel depth and surface normal maps across stereo pairs using **PatchMatch Stereo**.
- **Depth Map Fusion:** Filter inconsistent depth estimates across views and merge them into a **dense colored point cloud**.

### 6. Surface Reconstruction & Texturing
- **Meshing:** Convert the dense point cloud into a watertight or open triangle mesh via **Poisson surface reconstruction** or **Delaunay tetrahedralization**.
- **Mesh Cleanup:** Filter floating artifacts, decimate excessive triangles, and generate UV unwrapping coordinates.
- **Texture Projection:** Project and blend color from the sharpest, most front-facing undistorted source photos onto the mesh's UV atlas.

---

## 3D Tools: COLMAP

[COLMAP](https://colmap.github.io/) is the free, open-source program (BSD licence) that does steps 3 to 5: it finds where each photo was taken and turns the photos into 3D points. We use its official Python package, version 4.2.1.

### Install

You need Linux and [uv](https://docs.astral.sh/uv/). An NVIDIA graphics card is needed only for the detailed (`--dense`) model.

```bash
uv sync --group 3d
```

Check that it works and sees the graphics card:

```bash
uv run --group 3d python -c "import pycolmap; print(pycolmap.__version__, pycolmap.has_cuda)"
```

This should print `4.2.1 True`. The package installs into this project's `.venv` only, and no administrator password is needed.

### Run

```bash
uv run --group 3d python scripts/run_colmap.py <photo folder> <new output folder>
```

| Option | What it does |
|---|---|
| `--dense` | Also builds the detailed model, `dense.ply`. This is the slow part. |
| `--size 800` | Uses smaller pictures for `--dense`: faster, less detail |
| `--one-camera` | For photos all taken with the same lens, such as video frames |

The result is `sparse.ply`, plus the camera positions in `sparse/`. You can open `.ply` files in [MeshLab](https://www.meshlab.net/) or [CloudCompare](https://www.cloudcompare.org/). Our script stops at 3D points; surfaces and textures (step 6) are not built yet.

### Automatic updates

Put new photos in any folder inside `data/raw/`. A background timer adds them to the 3D model and makes a new viewer page. Setup and details: [docs/storage.md](docs/storage.md#automatic-3d-updates).

### First test, 27 December 2026

Run on an RTX 5090.

| Pictures | Placed | Points | Result |
|---|---|---|---|
| 22 pictures of our own drawn 3D building | 22 of 22 | 51,484 with `--dense` | Camera positions were off by about 0.6% of the distance to the building (median) |
| 112 small previews of the Registan, all three madrasas mixed | 9 of 112 | 302 | All nine show the front of Sher-Dor, one of them under a wrong title |

The first test shows that the software works. The second is **not yet a usable model**: the previews are small and few show the same side. The next step is 100 to 200 full-size photos of one building.

---

## Repository Structure

```text
tamaddun/
├── data/
│   ├── search/               # Image list (on GitHub), previews and database
│   ├── raw/                  # Downloaded photos with their sources (not on GitHub)
│   └── outputs/              # 3D results, linked to the big disk (not on GitHub)
├── docs/                     # Plans, design rules, storage guide, video sources
├── scripts/
│   ├── collect_photos.py     # Runs the whole plan alone and continues after interruptions
│   ├── download_photos.py    # Downloads large photos with author and licence
│   ├── run_colmap.py         # Builds 3D points from photos with COLMAP
│   ├── update_model.py       # Adds new photos to the 3D model by itself
│   └── publish_viewer.py     # Puts the 3D viewer online with Cloudflare
├── src/registan_search/      # Finds images and sorts them
├── tests/
└── README.md
```

Where the photos, videos and 3D results are kept, and how to rebuild them: [docs/storage.md](docs/storage.md).
