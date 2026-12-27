"""Put the current 3D viewer page on the internet with Cloudflare Workers. ANYONE CAN OPEN IT.

First sign in once:  npx wrangler@4.177.0 login --device
Then:                .venv/bin/python scripts/publish_viewer.py

--check prepares the page and tests the upload without publishing anything.
Take it offline:     npx wrangler@4.177.0 delete --name registan-3d
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

VIEWER = Path("data/outputs/live/current/viewer-3d.html")
SITE = Path("data/outputs/live/site")
LARGEST = 25 * 1024 * 1024  # Cloudflare's limit for one file
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; \
style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'
"""


def prepare(viewer: Path, site: Path) -> None:
    """Copy only the page, so that nothing else can be published by accident."""
    if not viewer.is_file():
        raise ValueError(f"{viewer}: no viewer page yet")
    if (size := viewer.stat().st_size) > LARGEST:
        raise ValueError(f"the page is {size / 1e6:.0f} MB; Cloudflare allows {LARGEST / 1e6:.0f}")
    shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True)
    shutil.copyfile(viewer, site / "index.html")
    (site / "_headers").write_text(HEADERS)


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish the 3D viewer page.")
    parser.add_argument("--check", action="store_true", help="test only, publish nothing")
    parser.add_argument("--viewer", type=Path, default=VIEWER)
    parser.add_argument("--name", default="registan-3d", help="first part of the web address")
    args = parser.parse_args()
    try:
        prepare(args.viewer, SITE)
    except (ValueError, OSError) as error:
        sys.exit(f"Error: {error}")
    command = ["npx", "--yes", "wrangler@4.177.0", "deploy", "--name", args.name]
    command += ["--assets", str(SITE.resolve()), "--compatibility-date", "2026-12-01"]
    sys.exit(subprocess.run(command + (["--dry-run"] if args.check else [])).returncode)


if __name__ == "__main__":
    main()
