#!/usr/bin/env python3
"""Fail only when a measure falls below the best this repository has recorded.

The coverage gate is a ratchet: the repository holds the best number it has
already recorded, and the bar only rises. It is not a threshold somebody
picked.

Irvan, 31 December 2026: "with the incomplete coverage making failures too
noisy, i am beginning to think we should rachet them", and then "yeah yeah
let's rachet them and let's see how many red we will still have". That
reverses the 27 December rule that the gate goes on at 100 and stays red until
it is covered: a check that is permanently red teaches everyone to ignore red.
100 stays a goal on the coverage page and in the roadmap, not a failing gate.

The floor is the best each measure has ever recorded here, read out of
coverage-history.json, so no run is held to a lower bar than the repository
already reached. A run with no history at all records its first number and
passes: there is nothing to fall below yet.

Exit codes: 0 every measure at or above its floor, 1 a measure fell below it,
2 no usable report.
"""

import argparse
import json
import os
import sys

MEASURES = ("statements", "branches", "functions", "lines")

DEFAULT_REPORT = os.path.join("coverage", "coverage-summary.json")
DEFAULT_HISTORY = "coverage-history.json"


def load_report(path):
    with open(path, encoding="utf-8") as handle:
        document = json.load(handle)
    total = document.get("total") or {}
    current = {}
    for measure in MEASURES:
        pct = (total.get(measure) or {}).get("pct")
        current[measure] = pct if isinstance(pct, (int, float)) else None
    return current


def load_floor(path):
    floor = {measure: None for measure in MEASURES}
    if not os.path.exists(path):
        return floor
    try:
        with open(path, encoding="utf-8") as handle:
            document = json.load(handle)
    except (json.JSONDecodeError, ValueError):
        return floor
    for point in document.get("points") or []:
        for measure in MEASURES:
            value = point.get(measure)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            if floor[measure] is None or value > floor[measure]:
                floor[measure] = value
    return floor


def show(value):
    return "   -  " if value is None else "%6.2f%%" % value


def gate(report_path, history_path):
    if not os.path.exists(report_path):
        print("coverage ratchet: no report at %s" % report_path, file=sys.stderr)
        print(
            "coverage ratchet: the tests did not run, so nothing was measured. A "
            "missing report is a failed gate, not a pass.",
            file=sys.stderr,
        )
        return 2
    try:
        current = load_report(report_path)
    except (json.JSONDecodeError, ValueError) as error:
        print(
            "coverage ratchet: %s is not a readable coverage report: %s"
            % (report_path, error),
            file=sys.stderr,
        )
        return 2
    if all(value is None for value in current.values()):
        print("coverage ratchet: %s holds no figures" % report_path, file=sys.stderr)
        return 1

    floor = load_floor(history_path)
    fell = [
        (measure, current[measure], floor[measure])
        for measure in MEASURES
        if current[measure] is not None
        and floor[measure] is not None
        and current[measure] < floor[measure]
    ]

    recorded = [measure for measure in MEASURES if floor[measure] is not None]
    print("coverage ratchet: floor is the best already recorded here\n")
    for measure in MEASURES:
        print("  %-11s %s   floor %s" % (measure, show(current[measure]), show(floor[measure])))
    print()

    if fell:
        for measure, now, was in fell:
            print(
                "coverage ratchet: %s fell to %.2f%%, below the %.2f%% already recorded here"
                % (measure, now, was)
            )
        print()
        print(
            "coverage ratchet: FAILED - %d measure%s below the floor"
            % (len(fell), "" if len(fell) == 1 else "s")
        )
        return 1

    if not recorded:
        print(
            "coverage ratchet: PASSED - this is the first number recorded here, "
            "so there is nothing to fall below yet"
        )
        return 0
    print("coverage ratchet: PASSED - every measure is at or above its floor")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", default=DEFAULT_REPORT)
    parser.add_argument("--history", default=DEFAULT_HISTORY)
    args = parser.parse_args(argv)
    return gate(args.report, args.history)


if __name__ == "__main__":
    sys.exit(main())
