"""Local A/B runner. Rebuild Review between measurements; keep the same student in memory."""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import day24
import day25


def measure(k6, env):
    cmd = [k6, "run", "--quiet", "--no-usage-report", "--duration"]
    script = str(Path(__file__).with_name("stats.js"))
    subprocess.run(cmd + ["5s", script], check=True, env=env, stdout=subprocess.DEVNULL)
    # stats.js enforces zero failures and checks the student's private history.
    with TemporaryDirectory() as directory:
        summary = Path(directory) / "summary.json"
        subprocess.run(cmd + ["20s", "--summary-export", str(summary), script], check=True, env=env)
        metrics = json.loads(summary.read_text(encoding="utf-8"))["metrics"]
        return metrics["http_reqs"]["rate"], metrics["http_req_duration"]["p(95)"]


def report(before, after):
    rate, p95 = before
    new_rate, new_p95 = after
    print(f"req/s: {rate:.2f} -> {new_rate:.2f} ({new_rate / rate - 1:+.1%})")
    print(f"P95 ms: {p95:.2f} -> {new_p95:.2f} ({new_p95 - p95:+.2f})")


def compare(pdf, k6, signal, seed_current=False):
    student, owner, guest, review, initial = day24.run(pdf)
    day25.exercise(student, owner, guest, review, initial, None)
    stats = day24.call(student, review + "/stats")
    env = dict(os.environ, REVIEW_BEARER=student["token"], COURSE=review.split("/")[-1],
               EXPECTED_COUNT=str(stats["count"]), K6_NO_USAGE_REPORT="true")

    def verify_history():
        assert day24.call(student, review + "/stats") == stats
        assert day24.call(owner, review + "/stats")["count"] == 0
        day24.call(guest, review + "/stats", 403)

    if seed_current:
        # Older builds did not round timestamps to PostgreSQL's microsecond precision.
        input("Restart the baseline Review service on the same database and press Enter: ")
    verify_history()
    print("BASELINE", flush=True)
    before = measure(k6, env)
    if signal:
        print("Waiting for rebuild", flush=True)
        for _ in range(360):
            if signal.exists():
                break
            time.sleep(1)
        else:
            raise TimeoutError("No rebuild signal")
    else:
        input("Restart the updated Review service and press Enter: ")
    verify_history()
    print("UPDATED", flush=True)
    report(before, measure(k6, env))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("k6")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--signal", type=Path)
    mode.add_argument("--seed-current", action="store_true",
                      help="Create attempts on the current build, then switch to the baseline interactively")
    args = parser.parse_args()
    if not __debug__ or (args.signal and args.signal.exists()):
        parser.error("Enable assertions and choose an unused signal path")
    compare(args.pdf, args.k6, args.signal, args.seed_current)
