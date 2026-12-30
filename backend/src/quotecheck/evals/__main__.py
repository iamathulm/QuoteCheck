"""Run the evals against a real model.

    uv run python -m quotecheck.evals run --split dev --arm both --repeat 1

Exits with 3 if a limit or an outage stopped it. Running it again carries on.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import get_args

from dotenv import load_dotenv
from pydantic_ai.models import Model

from quotecheck.config import Settings
from quotecheck.evals.arms import ARMS
from quotecheck.evals.cases import Split, load_cases
from quotecheck.evals.report import build_report, write_report
from quotecheck.evals.runner import provider_model, run_evals

EVALS = Path(__file__).parents[4] / "evals"


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m quotecheck.evals")
    run = parser.add_subparsers(dest="command", required=True).add_parser("run")
    run.add_argument("--split", choices=get_args(Split), required=True)
    run.add_argument("--arm", choices=[*ARMS, "both"], default="both")
    run.add_argument("--repeat", type=int, default=1)
    run.add_argument("--case", action="append", help="run only this case id (repeatable)")
    run.add_argument("--cache", type=Path, default=EVALS / "cache")
    run.add_argument("--out", type=Path, default=EVALS / "results")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, model: Model | None = None) -> int:
    args = _arguments(argv)
    say = partial(print, flush=True)
    if model is None:
        load_dotenv(".env")
        name = Settings().model
        model = provider_model(name)
    else:
        name = model.model_name

    cases = load_cases(args.split)
    if args.case:
        unknown = set(args.case) - {case.id for case in cases}
        if unknown:
            say(f"No such case in {args.split}: {', '.join(sorted(unknown))}")
            return 2
        cases = [case for case in cases if case.id in args.case]
    arms = ARMS if args.arm == "both" else (args.arm,)

    run = run_evals(cases, arms, model, name, args.cache, repeat=args.repeat, say=say)
    done = asyncio.run(run)

    # A run of chosen cases would replace the split's report with a partial one.
    if not args.case:
        report = build_report(done, cases, arms, split=args.split, model=name, repeat=args.repeat)
        write_report(report, args.out)

    if done.stopped:
        planned = len(done.results) + done.remaining
        say(f"Stopped: {done.stopped}. {done.remaining} of {planned} runs remain.")
        say("Run the same command again later to carry on.")
        return 3
    say(f"Finished {len(done.results)} runs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
