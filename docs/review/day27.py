"""Local rehearsal. Print checks only, never tokens or source passages."""
import re
import sys
from pathlib import Path
import day24
import day25


def compact(text):
    return re.sub(r"\s+", "", text)


def audit(pdf):
    student, owner, guest, review, initial = day24.run(pdf)
    turn = day24.call(student, review + "/chat")[-1]
    answer = turn["answer"]
    matches = list(re.finditer(r"\[(\d+)\]", answer))
    start = 0
    for match in matches:
        quote = compact(answer[start:match.start()])
        assert quote and quote in compact(turn["sources"][int(match[1]) - 1]["text"])
        start = match.end()
    assert matches and not answer[start:].strip()
    text = compact(answer)
    print("Citation matches:", len(matches), "of", len(matches))
    print("UDP facts (4 fields / 8 bytes / length formula):",
          "4个字段" in text, "8字节" in text, "8字节+数据长度" in text)
    for i, q in enumerate(initial["questions"], 1):
        assert q["question"].count("____") == 1
        assert all(option.strip() for option in q["options"])
        assert len(set(q["options"])) == 4
        assert q["explanation"] and q["source"]["note"]
        print("Question", i, "one blank, four choices, source and explanation")
    if initial["score"] < 5:
        day25.exercise(student, owner, guest, review, initial, None)
    else:
        print("Perfect paper, no retry available")
    empty = day24.call(owner, "/api/courses", json={"title": "Empty rehearsal course"})["id"]
    route = f"/review/{empty}"
    query = {"query": "UDP"}
    response = day24.call(owner, route + "/chat", json=query)
    assert not response["sources"] and "未找到" in response["answer"]
    day24.call(owner, route + "/exams", 422, json=query)
    print("PASS: empty course, no fabricated sources, generation rejected (422)")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    audit(Path(sys.argv[1]))
