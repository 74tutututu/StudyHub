"""Local rehearsal. Print checks only, never tokens or source passages."""
import re
import sys
from pathlib import Path
import day24
import day25


def compact(text):
    return re.sub(r"\s+", "", text)


def citation_text(text):
    return compact(re.sub(r"\[([0-9]+)\]", r"［\1］", text))


def check_answer(turn, original):
    answer = turn["answer"]
    original = citation_text(original)
    matches = list(re.finditer(r"\[(\d+)\]", answer))
    start = 0
    for match in matches:
        quote = compact(answer[start:match.start()])
        ref = int(match[1])
        assert 1 <= ref <= len(turn["sources"]), "Invalid source index"
        source = citation_text(turn["sources"][ref - 1]["text"])
        assert quote and quote in source, "Unsupported citation"
        assert quote in original, "Check citation against PDF"
        assert not re.search(r"20[～~–—-]60字节|头部长度字段只有4位", quote), "TCP detail in UDP demo"
        start = match.end()
    assert matches and not answer[start:].strip()
    text = compact(answer)
    assert re.search(r"UDP头[^。\[\]]*?(?<!\d)4个字段[^。\[\]]*?(?<!\d)8字节", text), "Missing UDP header facts"
    assert re.search(r"Length(?:字段)?[=＝](?:头部)?8字节\+数据长度", text, re.I), "Missing UDP length formula"
    return len(matches)


def check_paper(initial, original):
    assert len(initial["questions"]) == len(initial["answers"]) == 5
    original = compact(original)
    score = 0
    stems = set()
    manual = []
    for number, (q, answer) in enumerate(zip(initial["questions"], initial["answers"]), 1):
        stem = q["question"].split(" · ", 1)[-1]
        assert stem.count("____") == 1
        key = compact(stem).casefold().rstrip("。！？.!?")
        assert key not in stems, "Repeated prompt"
        stems.add(key)
        options = q["options"]
        assert len(options) == 4 and all(o.strip() for o in options)
        assert len({compact(o).casefold() for o in options}) == 4
        assert type(answer) is int and 0 <= answer < 4
        correct = q["correctAnswer"]
        assert type(correct) is int and 0 <= correct < 4
        source = compact(q["source"]["text"])
        assert q["source"]["note"]
        restored = [compact(stem.replace("____", option)) for option in options]
        assert [i for i, line in enumerate(restored) if line in source] == [correct], "Ambiguous or unsupported answer"
        assert "原文：" + restored[correct] == compact(q["explanation"]), "Explanation mismatch"
        if restored[correct] not in original:
            manual.append(number)
        score += answer == correct
    assert score == initial["score"], "Score mismatch"
    return manual


def audit(pdf):
    from pypdf import PdfReader

    original = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert original.strip(), "Use a searchable PDF"
    student, owner, guest, review, initial = day24.run(pdf)
    turn = day24.call(student, review + "/chat")[-1]
    hits = check_answer(turn, original)
    print("PASS: matched PDF citations", hits, "and three UDP facts")
    manual = check_paper(initial, original)
    print("PASS: five distinct prompts, unique source completions, explanations and score")
    print("Direct PDF matches:", 5 - len(manual), "of 5. Inspect manually:", manual)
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
