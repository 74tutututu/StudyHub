"""Local C acceptance. Run against an isolated live StudyHub stack only."""
import concurrent.futures as futures
import re
import secrets
import threading
import time
from pathlib import Path

import requests


def call(user, path, expected=200, **kwargs):
    port = 18082 if path.startswith("/review/") else 18081
    headers = {"Authorization": "Bearer " + user["token"]} if user else {}
    response = requests.request(
        "POST" if kwargs else "GET", f"http://127.0.0.1:{port}{path}",
        headers=headers, timeout=100, allow_redirects=False, **kwargs
    )
    if response.status_code != expected:
        detail = response.json().get("message", "") if "json" in response.headers.get("Content-Type", "") else ""
        raise RuntimeError(f"{path}: expected {expected}, got {response.status_code} {detail}")
    if expected == 200:
        return response.json() if "json" in response.headers.get("Content-Type", "") else response.content


def run(pdf):
    owner, student, guest = [
        call(None, "/api/auth/register", json={
            "name": "day24_" + secrets.token_hex(6), "password": secrets.token_hex(16)
        }) for _ in range(3)
    ]
    courses = "/api/courses"
    cid = call(owner, courses, json={"title": "Local C acceptance"})["id"]
    code = next(c["code"] for c in call(owner, courses) if c["id"] == cid)
    notes = f"{courses}/{cid}/notes"
    review = f"/review/{cid}"
    payload = {"query": "UDP 报文格式和传输层"}
    data = pdf.read_bytes()
    note = call(owner, notes, files={"file": (pdf.name, data, "application/pdf")})["id"]
    assert call(student, courses + "/join", json={"code": code})["id"] == cid
    assert call(student, f"{notes}/{note}") == data
    call(guest, f"{notes}/{note}", 403)
    call(guest, review + "/chat", 403, json=payload)
    call(guest, review + "/exams", 403, json=payload)
    print("PASS: JWT, invite, shared PDF, guest denied", flush=True)
    for _ in range(120):
        state = next(n["state"] for n in call(student, notes) if n["id"] == note)
        if state == "READY":
            break
        if state == "FAILED":
            raise RuntimeError("PDF indexing failed")
        time.sleep(2)
    else:
        raise TimeoutError("PDF not ready")
    turn = call(student, review + "/chat", json={"query": "UDP 头部有几个字段，共多少字节？Length 字段是否包含头部？"})
    refs = re.findall(r"\[(\d+)\]", turn["answer"])
    assert refs and all(1 <= int(i) <= len(turn["sources"]) for i in refs)
    assert all(s["note"] == note and s["title"] == pdf.name for s in turn["sources"])
    assert call(owner, review + "/chat") == []
    assert call(student, review + "/chat")[-1] == turn
    print("PASS: READY, citations and private history", refs, flush=True)
    exams = review + "/exams"
    try:
        paper = call(student, exams, json=payload)
    except RuntimeError as error:
        if "模型未提供足够的有效考点" not in str(error):
            raise
        print("First topic rejected: insufficient model terms. Trying a broader topic.", flush=True)
        paper = call(student, exams, json={"query": "传输层 TCP 和 UDP 的区别、流量控制和拥塞控制"})
    assert set(paper) == {"id", "questions"} and len(paper["questions"]) == 5
    assert len({q["question"] for q in paper["questions"]}) == 5
    for q in paper["questions"]:
        assert set(q) == {"question", "options"} and len(set(q["options"])) == 4
    assert call(student, review + "/stats")["results"] == []
    submit = exams + "/" + str(paper["id"])
    answers = [0, 1, 2, 3, 0]
    call(owner, submit, 404, json=answers)
    call(guest, submit, 403, json=answers)
    call(student, submit, 400, json=answers[:-1])
    print("PASS: public fields, pending stats, ownership and incomplete answers", flush=True)
    barrier = threading.Barrier(2)

    def race(values):
        barrier.wait(timeout=10)
        return requests.post("http://127.0.0.1:18082" + submit, json=values, timeout=40,
                             headers={"Authorization": "Bearer " + student["token"]})

    with futures.ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(race, [answers, [1, 2, 3, 0, 1]]))
    statuses = sorted(r.status_code for r in responses)
    assert statuses == [200, 409], statuses
    winner = next(i for i, r in enumerate(responses) if r.status_code == 200)
    result = responses[winner].json()
    assert result["answers"] == [answers, [1, 2, 3, 0, 1]][winner]
    assert len(result["questions"]) == 5
    score = 0
    for public, q, a in zip(paper["questions"], result["questions"], result["answers"]):
        assert public == {k: q[k] for k in public}
        assert q["source"]["note"] == note and 0 <= q["correctAnswer"] < 4
        restored = q["question"].split(" · ", 1)[-1].replace("____", q["options"][q["correctAnswer"]])
        assert restored in " ".join(q["source"]["text"].split())
        score += a == q["correctAnswer"]
    assert score == result["score"]
    call(student, submit, 409, json=answers)
    saved = call(student, review + "/stats")["results"]
    assert len(saved) == 1, len(saved)
    assert saved == [result], [k for k in result if result[k] != saved[0].get(k)]
    assert call(owner, review + "/stats")["results"] == []
    print("PASS: concurrent 200/409, one stored result, 5 verified sources, score", score)
    return student, owner, guest, review, result


if __name__ == "__main__":
    import sys
    if not __debug__:
        raise RuntimeError("Run without -O")
    run(Path(sys.argv[1]))
