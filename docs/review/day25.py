"""Extend day24 with a local retry exercise and optional k6 run."""
import os
import subprocess
import sys
from pathlib import Path

import day24
from day24 import call


def exercise(student, owner, guest, review, initial, k6):
    def stats(user=student):
        return call(user, review + "/stats")

    def retry():
        return call(student, review + "/retry", data=b"")

    def submit(paper, answers):
        return call(student, review + "/exams/" + str(paper["id"]), json=answers)

    call(guest, review + "/stats", 403)
    call(guest, review + "/retry", 403, data=b"")
    call(owner, review + "/retry", 422, data=b"")
    s = stats()
    assert s["count"] == 5 and s["correct"] == initial["score"]
    missed = [q for q, a in zip(initial["questions"], initial["answers"]) if a != q["correctAnswer"]]
    assert s["wrong"] == missed and missed, "Rerun if all five answers happened to be right"
    assert s["topics"] == list(dict.fromkeys(q["topic"] for q in missed))
    first = retry()
    assert first["questions"] == [{k: q[k] for k in ("question", "options")} for q in missed]
    assert stats() == s
    keys = [q["correctAnswer"] for q in missed]
    attempted = submit(first, [(keys[0] + 1) % 4] + keys[1:])
    assert attempted["score"] == len(keys) - 1
    assert stats()["wrong"] == missed[:1]
    last = retry()
    assert len(last["questions"]) == 1
    assert submit(last, keys[:1])["score"] == 1
    final = stats()
    assert final["count"] == 6 + len(keys) and final["correct"] == 5
    assert final["wrong"] == final["topics"] == []
    assert len(final["results"]) == 3 and stats(owner)["count"] == 0
    call(student, review + "/retry", 422, data=b"")
    print("PASS: pending", len(keys), "-> 1 -> 0, correct/count", 5, final["count"], flush=True)
    if k6:
        env = dict(os.environ, REVIEW_BEARER=student["token"], COURSE=review.split("/")[-1],
                   EXPECTED_COUNT=str(final["count"]), K6_NO_USAGE_REPORT="true")
        subprocess.run([k6, "run", "--quiet", "--no-usage-report",
                        str(Path(__file__).with_name("stats.js"))], env=env, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    exercise(*day24.run(Path(sys.argv[1])), k6=sys.argv[2] if len(sys.argv) > 2 else None)
