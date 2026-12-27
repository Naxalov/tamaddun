"""Collect every photo in the plan without supervision, and continue after any interruption.

.venv/bin/python scripts/collect_photos.py            do the work (normally run by the service)
.venv/bin/python scripts/collect_photos.py --status   show how far it is

Order: the Sher-Dor photos, a rough 3D model from them, then the other large photos.
What is finished is read from the files themselves, so it is safe to stop at any moment.
When Wikimedia asks for a break, the end of that break is saved and kept after a restart.
"""

import argparse
import fcntl
import json
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import httpx
from download_photos import LIST, choose, choose_rest, download, save

from registan_search.http import (
    WIKIMEDIA_AGENT,
    LimitReached,
    PoliteClient,
    SourceError,
    Unreachable,
)
from registan_search.models import ImageRecord

ROOT = Path(__file__).resolve().parents[1]
RAW = Path("data/raw")
MODEL = Path("data/outputs/sher-dor-202")
KEEP_FREE = 10e9  # bytes always left on the disk
FIRST_PAUSE, LONGEST_PAUSE = 30, 60  # seconds between photos
OFFLINE_WAIT = 120
PASSES = 3  # how often to try photos that fail on their own
MODEL_TRIES = 3


class State:
    """The few things that cannot be read from the files."""

    def __init__(self, path: Path):
        self.path = path
        try:
            self.data = json.loads(path.read_text())
        except (OSError, ValueError):  # first run, or a damaged file
            self.data = {}

    def get(self, name: str, default):
        return self.data.get(name, default)

    def set(self, **values) -> None:
        self.data.update(values, updated=time.time())
        save(self.path, json.dumps(self.data, ensure_ascii=False, indent=1).encode())


def wait_until(moment: float, sleep: Callable = time.sleep, now: Callable = time.time) -> None:
    """Short sleeps, so time spent with the computer suspended counts too."""
    while (left := moment - now()) > 0:
        sleep(min(left, 30))


def collect(
    records: list[ImageRecord],
    folder: Path,
    limit: int,
    state: State,
    client: httpx.Client,
    sleep: Callable = time.sleep,
    now: Callable = time.time,
) -> None:
    """Return when every photo is saved or has failed for a reason of its own."""
    problems: list[str] = []
    for number in range(1, PASSES + 1):
        while True:
            wait_until(state.get("not_before", 0), sleep, now)
            state.set(doing=f"downloading {folder.name}", pass_number=number)
            pause = state.get("pause", FIRST_PAUSE)
            http = PoliteClient(client, pause=pause, attempts=5, sleep=sleep)
            folder.mkdir(parents=True, exist_ok=True)
            used = sum(p.stat().st_size for p in folder.glob("*.jpg"))
            room = used + shutil.disk_usage(folder).free - KEEP_FREE
            api = PoliteClient(client, attempts=5, sleep=sleep)
            try:
                _, problems = download(http, records, folder, int(min(limit, room)), api)
                break
            except LimitReached as stop:
                state.set(
                    doing=f"waiting: Wikimedia asked for a break ({folder.name})",
                    not_before=now() + stop.seconds + 60,
                    pause=min(pause + 10, LONGEST_PAUSE),
                )
                print(f"{stop}; next pause {state.get('pause', 0)} s", flush=True)
            except Unreachable as stop:
                state.set(doing="waiting: no internet", not_before=now() + OFFLINE_WAIT)
                print(stop, flush=True)
        if not problems or problems[-1].startswith("stopped at"):
            break
    state.set(problems={**state.get("problems", {}), folder.name: problems})


def build_model(photos: Path, out: Path, state: State, run: Callable = subprocess.run) -> bool:
    """Build once. A half-built model is thrown away and started again."""
    if out.exists():
        return True
    tries = state.get("model_tries", 0)
    if tries >= MODEL_TRIES:
        return False
    if not out.parent.is_dir():  # the big disk is not connected
        state.set(model_problem="the disk for 3D results is not connected")
        return False
    state.set(doing="building the Sher-Dor model", model_tries=tries + 1)
    draft = out.with_name(out.name + ".part")
    shutil.rmtree(draft, ignore_errors=True)
    command = [sys.executable, str(ROOT / "scripts/run_colmap.py"), str(photos), str(draft)]
    try:
        done = run(command, timeout=3 * 3600).returncode == 0
    except subprocess.TimeoutExpired:
        done = False
    if done:
        draft.rename(out)
    state.set(model_problem=None if done else "COLMAP did not finish; see the service log")
    return done


def plan() -> tuple[list[ImageRecord], list[ImageRecord]]:
    records = [ImageRecord.model_validate_json(x) for x in LIST.read_text().splitlines()]
    first = choose(records, 202)
    return first, choose_rest(records, {r.id for r in first})


def work(state: State) -> None:
    first, rest = plan()
    with httpx.Client(
        headers={"User-Agent": WIKIMEDIA_AGENT}, timeout=120, follow_redirects=True
    ) as client:
        collect(first, RAW / "sher-dor", int(3e9), state, client)
        build_model(RAW / "sher-dor", MODEL, state)
        collect(rest, RAW / "registan", int(8e9), state, client)
        build_model(RAW / "sher-dor", MODEL, state)  # in case the disk was missing earlier
    state.set(doing="finished")


def report(state: State) -> str:
    first, rest = plan()
    lines, newest = [], 0.0
    for name, records in (("sher-dor", first), ("registan", rest)):
        files = [p for r in records if (p := RAW / name / f"{r.id}.jpg").exists()]
        newest = max([newest, *(p.stat().st_mtime for p in files)])
        size = sum(p.stat().st_size for p in files) / 1e6
        failed = len(state.get("problems", {}).get(name, []))
        lines.append(
            f"{name:9} {len(files)} of {len(records)} photos, {size:.0f} MB, {failed} failed"
        )
    lines.append(f"3D model  {'ready: ' + str(MODEL) if MODEL.exists() else 'not built yet'}")
    if state.get("model_problem", None):
        lines.append(f"          {state.get('model_problem', None)}")
    lines.append(f"now       {state.get('doing', 'not started')}")
    clock = "%d %b %H:%M:%S"
    if state.get("not_before", 0) > time.time():
        lines.append(
            f"continues {time.strftime(clock, time.localtime(state.get('not_before', 0)))}"
        )
    if newest:
        lines.append(f"last photo {time.strftime(clock, time.localtime(newest))}")
    lines.append(f"disk free {shutil.disk_usage(RAW).free / 1e9:.0f} GB")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect every photo in the plan.")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    state = State(RAW / "collect-state.json")
    if args.status:
        print(report(state))
        return
    with (RAW / "collect.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Already running.")
        try:
            work(state)
        except SourceError as error:
            sys.exit(f"Error: {error}")  # the service starts it again


if __name__ == "__main__":
    main()
