"""Offline regression checks for the live rehearsal validator."""
import unittest

from day27 import check_answer, check_paper


class RehearsalTest(unittest.TestCase):
    def setUp(self):
        self.fact = "UDP 头部有 4 个字段，共 8 字节。Length = 8 字节 + 数据长度。"
        self.turn = {"answer": self.fact + " [1]", "sources": [{"text": self.fact}]}
        self.paper = {"answers": [0, 0, 0, 0, 1], "score": 4, "questions": [
            {"question": f"填空 · Section {i} uses ____.", "correctAnswer": 0,
             "options": ["Alpha", "Bravo", "Charlie", "Delta"],
             "source": {"note": 1, "text": f"Section {i} uses Alpha."},
             "explanation": f"原文：Section {i} uses Alpha."} for i in range(5)]}
        self.original = ' '.join(q['source']['text'] for q in self.paper['questions'])
        self.first = self.paper["questions"][0]

    def check_turn(self):
        return check_answer(self.turn, " ".join(s["text"] for s in self.turn["sources"]))

    def test_complete(self):
        self.assertEqual(self.check_turn(), 1)
        self.assertEqual(check_paper(self.paper, self.original), [])

    def test_summary_is_not_a_pdf_quote(self):
        with self.assertRaisesRegex(AssertionError, "PDF"):
            check_answer(self.turn, "Unrelated page.")
        self.assertEqual(check_paper(self.paper, self.original.replace("Section 3", "Summary")), [4])

    def test_wrong_citation(self):
        for ref in (0, 2):
            self.turn["answer"] = self.fact + f" [{ref}]"
            with self.assertRaises(AssertionError):
                self.check_turn()

    def test_invented_text(self):
        self.turn["answer"] = "extra" + self.turn["answer"]
        with self.assertRaises(AssertionError):
            self.check_turn()

    def test_missing_facts_even_with_valid_quote(self):
        for text in ("UDP头有4个字段，8字节。", self.fact.replace("4 个", "14 个")):
            with self.assertRaises(AssertionError):
                check_answer({"answer": text + " [1]", "sources": [{"text": text}]}, text)

    def test_multiple_supported_choices(self):
        self.first["source"]["text"] += " Section 0 uses Bravo."
        with self.assertRaises(AssertionError):
            check_paper(self.paper, self.original)

    def test_unrelated_tcp_line_even_with_valid_citation(self):
        tcp = "头部长度字段只有 4 位，对应 20～60 字节。"
        self.turn["answer"] += tcp + " [2]"
        self.turn["sources"].append({"text": tcp})
        with self.assertRaisesRegex(AssertionError, "TCP"):
            self.check_turn()

    def test_literal_source_numbers(self):
        self.turn["sources"][0]["text"] += "[42]"
        self.turn["answer"] = self.fact + "［42］ [1]"
        self.assertEqual(self.check_turn(), 1)

    def test_duplicate_prompts(self):
        self.paper["questions"][1]["question"] = "填空 · Section 0 uses ____！"
        with self.assertRaisesRegex(AssertionError, "Repeated"):
            check_paper(self.paper, self.original)

    def test_inconsistent_explanation(self):
        self.first["explanation"] = "Unrelated."
        with self.assertRaises(AssertionError):
            check_paper(self.paper, self.original)

    def test_wrong_grade(self):
        self.paper["score"] = 5
        with self.assertRaises(AssertionError):
            check_paper(self.paper, self.original)


if __name__ == "__main__":
    unittest.main()
