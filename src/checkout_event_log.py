"""Record an equipment checkout while optional retention diagnostics load."""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event


def read_retention(started, release, fail):
    """Simulate a retention reader held open by an explicit release signal."""
    started.set()
    release.wait()
    if fail:
        raise OSError("simulated retention lookup failure")
    return 30


def run_checkout(path, equipment, fail, control, output):
    """Append the checkout independently of the gated lookup result."""
    started = Event()
    release = Event()
    entry = dict(event="checkout", equipment=equipment)
    with ThreadPoolExecutor(max_workers=1) as executor:
        lookup = executor.submit(read_retention, started, release, fail)
        try:
            started.wait()
            with path.open("a", encoding="utf-8") as journal:
                journal.write(json.dumps(entry) + "\n")
            print(json.dumps(dict(entry=entry, retention="unknown")), file=output, flush=True)
            if control.readline().strip() != "release":
                raise ValueError("checkout recorded; expected 'release' on stdin")
        finally:
            release.set()

        try:
            days = lookup.result()
        except OSError as error:
            status = dict(retention="error", reason=str(error))
        else:
            status = dict(retention="known", days=days)
        print(json.dumps(status), file=output, flush=True)


def main():
    """Run a local checkout with manual control over the simulated lookup."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("equipment")
    parser.add_argument("--fail-retention", action="store_true")
    args = parser.parse_args()
    if not args.equipment.strip():
        parser.error("equipment ID must be nonempty")
    try:
        run_checkout(args.journal, args.equipment, args.fail_retention, sys.stdin, sys.stdout)
    except (OSError, ValueError) as error:
        parser.error(str(error))
