# Checkout Event Log

An equipment clerk can record a checkout while the application looks up journal retention. The synthetic camera-7 checkout is written while retention is unknown. A release signal lets the lookup report 30 days or a simulated error.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The build interpreter needs setuptools 68 or newer. The installed command uses only the Python standard library.

Open Bash in the checkout root and install a wheel into a temporary environment. The commands below run the installed CLI from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
printf 'release\n' | checkout-event-log checkout.jsonl camera-7 > success.jsonl
printf 'release\n' | checkout-event-log checkout.jsonl tripod-3 --fail-retention > failure.jsonl
python -c 'import json; read=lambda p:[json.loads(s) for s in open(p)]; a,b=read("success.jsonl"),read("failure.jsonl"); assert [r["retention"] for r in a+b] == ["unknown","known","unknown","error"]; assert a[1]["days"] == 30; assert [r["equipment"] for r in read("checkout.jsonl")] == ["camera-7","tripod-3"]; print("Both checkouts recorded")'
```

For a manual pause, run `checkout-event-log paused.jsonl camera-7` without a pipe. After it prints `unknown`, read `paused.jsonl` from another terminal before typing `release` and pressing Enter. Each invocation appends one checkout. The simulated lookup error is reported separately after acceptance.

## Engineering decision

Waiting for retention before appending would delay checkout visibility. The lookup waits on a worker event while the caller closes the append before announcing acceptance. The integration test withholds the release line until it can read the entry from the journal.

See the [implementation](src/checkout_event_log.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
