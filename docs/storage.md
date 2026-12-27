# Where the large files are

GitHub holds only the code, the documents and the image list. Photos, videos and 3D results are too large, and each photo has its own licence, so they stay on the Linux PC.

## Overview

| What | Path in the project | Real place | Expected size | If lost |
|---|---|---|---|---|
| Photos of Sher-Dor | `data/raw/sher-dor/` | Main disk (SSD) | about 1 GB | Download again |
| Other Registan photos | `data/raw/registan/` | Main disk (SSD) | up to 8 GB | Download again |
| 3D results | `data/outputs/` | **Big disk**: `/mnt/data11/naxalov/tamaddun/outputs/` | grows, many GB | Build again from the photos |
| Small previews | `data/search/previews/` | Main disk | 56 MB | Download again |
| Search database | `data/search/collection.db` | Main disk | small | Search again; the image list itself is on GitHub |
| Finished videos | `docs/video/*.mp4` | Main disk | 660 MB | Render again, which also needs the voice clips and sounds |
| Voice clips and sounds | `docs/video/voice/`, `docs/video/sounds/` | Main disk | 3 MB | **Cannot be rebuilt exactly: keep a copy** |

None of these are on GitHub; `.gitignore` keeps them out. There is no backup of them yet.

## Full paths on the Linux PC

```text
Project              /home/naxalov/github/tamaddun/
Sher-Dor photos      /home/naxalov/github/tamaddun/data/raw/sher-dor/
Other photos         /home/naxalov/github/tamaddun/data/raw/registan/
Photo sources        /home/naxalov/github/tamaddun/data/raw/sher-dor/sources.jsonl
                     /home/naxalov/github/tamaddun/data/raw/registan/sources.jsonl
Image list           /home/naxalov/github/tamaddun/data/search/candidates.jsonl
Search database      /home/naxalov/github/tamaddun/data/search/collection.db
Previews             /home/naxalov/github/tamaddun/data/search/previews/
3D results           /mnt/data11/naxalov/tamaddun/outputs/
  shortcut to them   /home/naxalov/github/tamaddun/data/outputs
Videos               /home/naxalov/github/tamaddun/docs/video/
Voice clips          /home/naxalov/github/tamaddun/docs/video/voice/
Sounds               /home/naxalov/github/tamaddun/docs/video/sounds/
```

## Folders

```text
data/
├── search/
│   ├── candidates.jsonl          the image list, one image per line (on GitHub)
│   ├── collection.db             working database
│   └── previews/<id>.img         small previews
├── raw/
│   ├── sher-dor/                 the 202 photos of the first 3D test
│   │   ├── <id>.jpg
│   │   └── sources.jsonl         one line per photo
│   └── registan/                 the other 1,029 large photos, same layout
└── outputs/  ->  /mnt/data11/naxalov/tamaddun/outputs/
    └── <model name>/             one folder per COLMAP run
        ├── database.db           features and matches
        ├── sparse/<n>/           camera positions and points, one folder per separate piece
        ├── sparse.ply            rough 3D points of the largest piece
        ├── dense/                working files of the detailed model (the largest part)
        └── dense.ply             detailed 3D points
```

`dense/` and `dense.ply` exist only after a run with `--dense`.

## Names

- **Photo:** `<id>.jpg`, for example `img_f1cbcda1ab812df4.jpg`. The same id is used in `candidates.jsonl`, `sources.jsonl` and the COLMAP results, so every 3D point can be traced back to its photos.
- **Model:** the building, then what is special about the run, such as `sher-dor-first46` (the first 46 photos). Every run needs a new folder; the script refuses to write into a used one.

## Sources and licences

`sources.jsonl` sits beside the photos and is updated after every download. For each photo it keeps the web page, image address, title, author, date taken, licence and the search that found it. Most licences (CC BY, CC BY-SA) require naming the author, so **always move this file together with the photos**.

Photos wider than 3840 pixels are saved as Wikimedia's own 3840-pixel copies. The first three Sher-Dor photos are full-size originals. `width`, `height` and `source_sha1` always describe the original.

## Get or rebuild the files

```bash
uv run python scripts/download_photos.py data/raw/sher-dor --pause 20
uv run python scripts/download_photos.py data/raw/registan --rest --max-gb 8 --pause 20
uv run --group 3d python scripts/run_colmap.py data/raw/sher-dor data/outputs/<model name>
```

These commands do one job once. For the whole plan, use the background service below; do not run both at the same time.

## Automatic collection

`scripts/collect_photos.py` does the whole plan alone: the Sher-Dor photos, a rough 3D model from them, then the other photos. It runs as a background service called `registan-photos`.

| What happens | What it does |
|---|---|
| The PC restarts | Starts again at boot, without anyone signing in, and continues with the next missing photo |
| The internet is lost | Tries again about every 2 minutes until it is back |
| Wikimedia asks for a break | Waits as long as asked, even after a restart, then goes slower (30 to 60 seconds between photos) |
| The program crashes | Starts again after 1 minute |
| One photo cannot be downloaded | Goes on with the others and tries it twice more at the end |
| The disk is nearly full | Stops downloading when 10 GB is left |
| The big disk is missing | Downloads anyway and tries the 3D model again at the end |

Check it:

```bash
.venv/bin/python scripts/collect_photos.py --status
```

```bash
journalctl --user -u registan-photos -n 30
```

Stop it, also after a restart, or start it again:

```bash
systemctl --user disable --now registan-photos
```

```bash
systemctl --user enable --now registan-photos
```

Set it up on a new computer, with the project in `~/github/tamaddun`:

```bash
uv sync --group 3d
mkdir -p ~/.config/systemd/user
cp scripts/registan-photos.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now registan-photos
loginctl enable-linger
```

The last command lets the service run when nobody is signed in.

## Automatic 3D updates

`scripts/update_model.py` adds new photos to the 3D model. A timer called `registan-model` runs it every 10 minutes, also after a restart. It starts from the Sher-Dor model of 202 photos and makes that model grow.

**To add photos:** put them in any folder inside `data/raw/`, for example `data/raw/my-photos/`. Nothing else is needed. If there is a `sources.jsonl` beside them, the authors and licences appear in the viewer.

1. Wait until no new photo has arrived for 10 minutes.
2. Compare each new photo with all the others.
3. Place the photos that fit. Photos that do not fit are kept and tried again with every later update.
4. Check that the photos placed earlier are still where they were. If not, keep the earlier model.
5. Fill in the points and make a new viewer page.

When the new photos are at most 10% of the model, the earlier photos stay fixed and only the new ones are worked out, which is much faster.

```text
data/outputs/live/
├── current/                  link to the newest finished version
│   ├── viewer-3d.html        the 3D viewer
│   ├── dense.ply             the points
│   ├── sparse/               camera positions
│   └── report.json           how many photos and points
├── versions/<date_time>/     the last 3 versions
├── model/, database.db       what the next update continues from
├── dense/                    working files, the largest part
└── state.json                photos already tried, last result
```

| What happens | What it does |
|---|---|
| The PC restarts or the run is stopped | Continues with what was not finished |
| A photo is damaged | Leaves it out and goes on |
| An update fails 3 times | Keeps the earlier model and waits for other photos; `--now` tries anyway |
| The big disk has less than 60 GB free | Does not start |
| It needs more than 20 GB of memory | Is stopped, so other programs on the PC are safe |

```bash
.venv/bin/python scripts/update_model.py --status
```

```bash
journalctl --user -u registan-model -n 30
```

Stop it, or switch it on (also on a new computer, after copying the two files):

```bash
systemctl --user disable --now registan-model.timer && systemctl --user stop registan-model.service
```

```bash
cp scripts/registan-model.{service,timer} ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now registan-model.timer
```

## Put the viewer online

`scripts/publish_viewer.py` puts the current viewer page on the internet with Cloudflare Workers. **Anyone can open it.** It publishes only that one page, and only when someone runs it; updates of the model do not go online by themselves. The page may be at most 25 MiB.

```bash
npx wrangler@4.177.0 login --device
```

```bash
.venv/bin/python scripts/publish_viewer.py
```

## Put the 3D results on another disk

`data/outputs` is a link, so the commands stay the same wherever the files are. On a new computer, before the first run:

```bash
mkdir -p <big disk>/tamaddun/outputs
ln -s <big disk>/tamaddun/outputs data/outputs
```

Without a big disk, use a normal folder: `mkdir -p data/outputs`.

The big disk is shared with other people who use this PC and is a slower hard drive. Use it for results that can be rebuilt, not as a backup. Check the free space before a `--dense` run: `df -h data/outputs/`.
