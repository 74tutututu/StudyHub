"""Offline tests for the panel deadline. No Docker, credentials or network."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('monitor', Path(__file__).with_name('check-monitor.py'))
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.reset_until = 0
        self.ready_at = 0
        self.up = 1
        self.requests = []

    def sleep(self, seconds):
        self.now += seconds
        self.assertLessEqual(self.now, 180)

    def query(self, expr, auth, timestamp, deadline):
        both = dict(learning=1, review=1)
        if expr.startswith('up{'):
            return dict(both, learning=self.up)
        if 'resets(' in expr:
            return {'learning': 1} if self.now < self.reset_until else {}
        if expr.startswith('count'):
            return dict(learning=69, review=69)
        if expr == '6' and self.now < self.ready_at:
            return {}
        return {1: {'learning': self.up}, 2: {'review': 1}}.get(int(expr), both)

    def check(self, strict=True, probe=True):
        def ping(deadline):
            self.requests.append(self.now)

        with patch.object(monitor, 'time') as clock, patch.object(monitor, 'query', self.query), \
                patch.object(monitor, 'ping_docs', ping):
            clock.monotonic.side_effect = clock.time.side_effect = lambda: self.now
            clock.sleep.side_effect = self.sleep
            monitor.wait_panels({i: str(i) for i in range(1, 11)}, None, strict, probe)

    def test_cli_report(self):
        rows = {i: self.query(str(i), None, None, None) for i in range(1, 11)}
        with patch.object(monitor.sys, 'argv', ['check-monitor.py', '--require-p95']), \
                patch.object(monitor, 'authorization', return_value=''), \
                patch.object(monitor, 'wait_for'), \
                patch.object(monitor, 'query', return_value=rows[6]), \
                patch.object(monitor, 'wait_panels', return_value=(rows, {})):
            monitor.main()

    def test_immediate(self):
        self.check()
        self.assertEqual((self.now, self.requests), (0, []))

    def test_late_scrape(self):
        self.ready_at = 85
        self.check()
        self.assertEqual((self.now, self.requests), (85, []))

    def test_reset_and_refresh(self):
        self.reset_until = 125
        self.ready_at = 145
        self.check()
        self.assertEqual((self.now, self.requests), (145, [125]))

    def test_strict_timeout(self):
        self.ready_at = 181
        with self.assertRaisesRegex(ValueError, '180s.*samples'):
            self.check()
        self.assertEqual((self.now, self.requests), (180, [120]))

    def test_passive_timeout(self):
        self.ready_at = 181
        with self.assertRaisesRegex(ValueError, '180s'):
            self.check(probe=False)
        self.assertEqual(self.requests, [])

    def test_ordinary_timeout(self):
        self.query_original = self.query
        self.query = lambda expr, *args: {} if expr == '9' else self.query_original(expr, *args)
        with self.assertRaisesRegex(ValueError, '60s'):
            self.check(strict=False)
        self.assertEqual((self.now, self.requests), (60, []))

    def test_down_is_not_a_sample_timeout(self):
        self.up = 0
        with self.assertRaisesRegex(ValueError, 'target down'):
            self.check()
        self.assertEqual((self.now, self.requests), (0, []))


if __name__ == '__main__':
    unittest.main()
