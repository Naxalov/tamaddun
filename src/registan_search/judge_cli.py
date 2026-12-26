"""Judge images and measure the judge: `uv run registan-judge sample|previews|run|score`."""

import argparse
import json
import random
import sys
import time
from pathlib import Path

import httpx

from .commons import NAME as COMMONS
from .http import USER_AGENT, PoliteClient, SourceError
from .judge import HOST, MODEL, VERSION, Judge, JudgeError
from .models import ImageRecord
from .previews import fetch_previews, preview_path
from .store import Store

COMMONS_PAUSE = 11  # Commons answered HTTP 429 when previews were requested faster


def is_doubtful(record: ImageRecord, words: list[str]) -> bool:
    """Found only by a text search, or in a category that often holds other things."""
    categories = [s.query.lower() for s in record.found_at if s.query.startswith("Category:")]
    return not categories or any(word in name for name in categories for word in words)


def pick_sample(
    records: list[ImageRecord], words: list[str], size: int = 100, doubtful: int = 40, seed: int = 1
) -> list[dict]:
    """Mostly random images, plus extra doubtful ones so off-topic images are tested too."""
    chance = random.Random(seed)
    pool = sorted((r for r in records if r.status == "candidate"), key=lambda r: r.id)
    chosen = chance.sample(pool, size - doubtful)
    taken = {r.id for r in chosen}
    extra = [r for r in pool if r.id not in taken and is_doubtful(r, words)]
    sample = [{"id": r.id, "group": "random"} for r in chosen]
    sample += [{"id": r.id, "group": "doubtful"} for r in chance.sample(extra, doubtful)]
    chance.shuffle(sample)
    return sample


def score(sample: list[dict], answers: dict[str, str], judgements: dict[str, dict]) -> dict:
    """Compare the judge with the person. The person's "unsure" answers are not scored."""

    def count(rows):
        pairs = [(answers[r["id"]], judgements[r["id"]]["shows_registan"]) for r in rows]
        yes = [judge for person, judge in pairs if person == "yes"]
        no = [judge for person, judge in pairs if person == "no"]
        right = yes.count("yes") + no.count("no")
        return {
            "scored": len(yes) + len(no),
            "right": right,
            "right_share": round(right / (len(yes) + len(no)), 3) if yes or no else None,
            "always_yes_share": round(len(yes) / (len(yes) + len(no)), 3) if yes or no else None,
            "registan": len(yes),
            "registan_wrongly_called_no": yes.count("no"),
            "off_topic": len(no),
            "off_topic_caught": no.count("no"),
            "judge_unsure": yes.count("unsure") + no.count("unsure"),
        }

    ready = [r for r in sample if answers.get(r["id"]) in ("yes", "no") and r["id"] in judgements]
    return {
        "all": count(ready),
        "random": count([r for r in ready if r["group"] == "random"]),
        "doubtful": count([r for r in ready if r["group"] == "doubtful"]),
        "person_unsure": sum(answers.get(r["id"]) == "unsure" for r in sample),
        "not_compared": len(sample)
        - len(ready)
        - sum(answers.get(r["id"]) == "unsure" for r in sample),
        "disagreements": [
            {
                "id": r["id"],
                "person": answers[r["id"]],
                "judge": judgements[r["id"]]["shows_registan"],
                "reason": judgements[r["id"]]["reason"],
            }
            for r in ready
            if answers[r["id"]] != judgements[r["id"]]["shows_registan"]
        ],
    }


def run(judge: Judge, store: Store, records: list[ImageRecord], previews: Path) -> list[str]:
    """Judge each image and save each answer at once, so a stopped run can continue."""
    problems = []
    for number, record in enumerate(records, 1):
        path, started = preview_path(previews, record), time.monotonic()
        if not path.exists():
            problems.append(f"{record.id}: no preview")
            continue
        try:
            answer = judge.judge(record, path.read_bytes())
        except (JudgeError, httpx.HTTPStatusError) as error:
            problems.append(f"{record.id}: {error}")
            print(f"  {number}/{len(records)} {record.id} ERROR {error}", flush=True)
            continue
        store.save_judgement(record.id, answer)
        print(
            f"  {number}/{len(records)} {record.id} {answer['shows_registan']} "
            f"{answer['confidence']:.2f} {time.monotonic() - started:.0f}s "
            f"| {(record.title or '')[:60]} | {answer['reason']}",
            flush=True,
        )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["sample", "previews", "run", "score"])
    parser.add_argument("--data", type=Path, default=Path("data/search"))
    parser.add_argument("--all", action="store_true", help="every candidate, not only the sample")
    parser.add_argument("--id", action="append", help="only these image ids")
    parser.add_argument("--again", action="store_true", help="repeat finished judgements")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--gpu-layers", type=int, help="limit graphics memory used by the model")
    args = parser.parse_args(argv)

    check, previews = args.data / "check", args.data / "previews"
    sample_file = check / "sample.json"
    store = Store(args.data / "collection.db")
    try:
        records = store.records()
        if args.action == "sample":
            if sample_file.exists():
                parser.error(f"{sample_file} exists; delete it to pick a new sample")
            settings = json.loads((args.data / "sources.json").read_text(encoding="utf-8"))
            words = settings["judging"]["doubtful_category_words"]
            check.mkdir(exist_ok=True)
            sample = pick_sample(records, words)
            sample_file.write_text(json.dumps(sample, indent=1) + "\n", encoding="utf-8")
            print(f"picked {len(sample)} images")
            return 0

        if args.id:
            wanted = set(args.id)
        elif args.all and args.action != "score":
            wanted = {r.id for r in records if r.status == "candidate"}
        else:
            sample = json.loads(sample_file.read_text(encoding="utf-8"))
            wanted = {row["id"] for row in sample}
        chosen = [r for r in records if r.id in wanted]

        if args.action == "score":
            answers = json.loads((check / "answers.json").read_text(encoding="utf-8"))
            result = score(sample, answers, {r.id: r.judgement for r in chosen if r.judgement})
            text = json.dumps(result, ensure_ascii=False, indent=2)
            (check / "score.json").write_text(text + "\n", encoding="utf-8")
            print(text)
            return 0

        if args.action == "previews":
            with httpx.Client(
                headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True
            ) as client:
                problems = []
                for pause, commons in ((1, False), (COMMONS_PAUSE, True)):
                    group = [r for r in chosen if (r.found_at[0].source == COMMONS) == commons]
                    try:
                        problems += fetch_previews(PoliteClient(client, pause), group, previews)
                    except SourceError as error:
                        problems.append(str(error))
        else:
            todo = [
                r
                for r in chosen
                if args.again
                or not r.judgement
                or (r.judgement.get("version"), r.judgement.get("model")) != (VERSION, args.model)
            ]
            with httpx.Client(timeout=600) as client:
                judge = Judge(client, args.model, args.host, args.gpu_layers)
                try:
                    problems = run(judge, store, todo, previews)
                except httpx.TransportError as error:
                    problems = [f"Ollama did not answer at {args.host}: {error}"]
            store.export(args.data / "candidates.jsonl")
    finally:
        store.close()
    print(f"finished with {len(problems)} problems", *problems, sep="\n  ")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
