#!/usr/bin/env python3
"""Fill `source` on the points already recorded in this repository's coverage history, once.

Every point that carries a commit can have its source hash computed after the fact, with the
same function the recorder uses over the same measured paths. This runs one time, in a full
clone, when the ratchet starts comparing by source: without it every point is incomparable and
the tolerance stays at 0.00 until two runs happen to share a source.

It adds one key per point and nothing else. No figure, no floor and no scope is touched.

A point that cannot be filled is counted under the reason it could not be, and the two reasons
are not the same thing:

  no commit    recorded before the recorder took --commit, so there is no commit to resolve a
               path at. Nothing can ever fill it, and it is not a fault of the backfill.
  unresolved   it has a commit, but that commit or a measured path is not in this clone.

    python3 tools/backfill_source.py --source-path grader.js --source-path web.js
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import coverage_point  # noqa: E402

DEFAULT = os.path.join(ROOT, "coverage-history.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description="fill the source hash on recorded coverage points")
    ap.add_argument("--history", default=DEFAULT)
    ap.add_argument("--source-path", action="append", default=[], required=True,
                    help="a path this repository's coverage tool measures (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="report what would be filled, write nothing")
    args = ap.parse_args(argv)

    with open(args.history, encoding="utf-8") as handle:
        document = json.load(handle)

    filled = 0
    already = 0
    no_commit = 0
    unresolved = 0
    for point in document.get("points") or []:
        if point.get("source"):
            already += 1
            continue
        if not point.get("commit"):
            no_commit += 1
            continue
        source = coverage_point.source_hash(point["commit"], args.source_path)
        if not source:
            unresolved += 1
            continue
        point["source"] = source
        filled += 1

    if not args.dry_run and filled:
        with open(args.history, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=1)
            handle.write("\n")

    print("backfill_source: %d filled, %d already carried one, %d with no commit, %d unresolved"
          % (filled, already, no_commit, unresolved))
    if no_commit:
        print("backfill_source: the %d with no commit were recorded before the recorder took "
              "--commit, so no source can ever be derived for them; they still set the floor, "
              "they just cannot pair with anything" % no_commit)
    if unresolved:
        print("backfill_source: the %d unresolved have a commit this clone cannot reach, or a "
              "measured path that was not there yet; they are left exactly as they were" % unresolved)
    return 0


if __name__ == "__main__":
    sys.exit(main())
