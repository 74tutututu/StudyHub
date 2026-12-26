"""Local A/B runner. Rebuild Review between measurements; keep the same student in memory."""
import argparse
import os
import subprocess
import time
from pathlib import Path

import day24
import day25


def measure(k6, env):
    for duration in ("5s", "20s"):
        subprocess.run([k6, "run", "--quiet", "--no-usage-report", "--duration", duration,
                        str(Path(__file__).with_name("stats.js"))], check=True, env=env,
                       stdout=subprocess.DEVNULL if duration == "5s" else None)


def compare(pdf, k6, signal):
    student, owner, guest, review, initial = day24.run(pdf)
    day25.exercise(student, owner, guest, review, initial, None)
    stats = day24.call(student, review + "/stats")
    env = dict(os.environ, REVIEW_BEARER=student["token"], COURSE=review.split("/")[-1],
               EXPECTED_COUNT=str(stats["count"]), K6_NO_USAGE_REPORT="true")
    print("BASELINE", flush=True)
    measure(k6, env)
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
    assert day24.call(student, review + "/stats") == stats
    assert day24.call(owner, review + "/stats")["count"] == 0
    day24.call(guest, review + "/stats", 403)
    print("UPDATED", flush=True)
    measure(k6, env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("k6")
    parser.add_argument("--signal", type=Path)
    args = parser.parse_args()
    if not __debug__ or (args.signal and args.signal.exists()):
        parser.error("Enable assertions and choose an unused signal path")
    compare(args.pdf, args.k6, args.signal)
