"""Verify that the installed CLI records checkouts before diagnostics are released."""

import json
import selectors
import subprocess
import tempfile
import unittest
from pathlib import Path


class CheckoutTests(unittest.TestCase):
    """Observe journal visibility while the worker remains explicitly gated."""

    def test_checkout_is_visible_before_release_and_retention_succeeds(self):
        """Read the recorded checkout before releasing the simulated retention lookup."""
        self.run_gated([], {"retention": "known", "days": 30})

    def test_checkout_remains_visible_if_retention_fails(self):
        """Keep the same journal entry after a separate diagnostic error."""
        self.run_gated(["--fail-retention"],
                       {"retention": "error", "reason": "simulated retention lookup failure"})

    def run_gated(self, args, expected):
        """Use the pipe and a file read to prove application-visible ordering."""
        with tempfile.TemporaryDirectory() as work:
            journal = Path(work) / "checkout.jsonl"
            cmd = ["checkout-event-log", str(journal), "camera-7", *args]
            entry = {"event": "checkout", "equipment": "camera-7"}
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) as process:
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(process.stdout, selectors.EVENT_READ)
                        self.assertTrue(selector.select(timeout=5), "checkout status was never emitted")
                    self.assertEqual(json.loads(process.stdout.readline()), dict(entry=entry, retention="unknown"))
                    self.assertEqual(json.loads(journal.read_text()), entry)
                    stdout, stderr = process.communicate("release\n", timeout=5)
                    self.assertEqual(process.returncode, 0, stderr)
                    self.assertEqual(json.loads(stdout), expected)
                    self.assertEqual(json.loads(journal.read_text()), entry)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.communicate(timeout=5)
