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

## Repository Structure

```text
registan-3d/
├── data/
│   ├── raw/
│   │   ├── web/              # Public web scraped images
│   │   ├── social/           # Instagram, Telegram, YouTube images & videos
│   │   └── mobile_app/       # Controlled captures from custom mobile app
│   ├── processed/
│   │   └── images/           # Cleaned, deduplicated, and extracted keyframes
│   └── outputs/
│       ├── sparse/           # SfM sparse point clouds & camera poses
│       ├── dense/            # MVS depth maps, fused.ply, and meshes
│       └── web_viewer/       # Potree / Three.js export assets
├── scripts/
│   ├── extract_frames.py     # Keyframe extraction & blur filtering
│   └── run_colmap.sh         # Headless COLMAP pipeline runner
└── README.md
```
