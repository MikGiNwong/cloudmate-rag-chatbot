import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from scripts import verify_chat


class VerifyChatTests(unittest.TestCase):
    def setUp(self):
        self.case = {"id": "iam", "question": "IAM?", "expected_status": "answered", "expected_sources": ["iam-basics"]}
        self.payload = {"status": "answered", "answer": "역할 설명 [1]", "sources": [{
            "id": 1, "doc_id": "iam-basics", "title": "IAM", "url": "https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html"}]}

    def test_url_validation(self):
        self.assertEqual(verify_chat.chat_url("https://example.com"), "https://example.com/chat")
        self.assertEqual(verify_chat.chat_url("http://127.0.0.1:8000/chat"), "http://127.0.0.1:8000/chat")
        for value in ("http://example.com", "https://user:password@example.com", "https://example.com?token=x", "file:///tmp/data"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                verify_chat.chat_url(value)

    def test_expected_citations_and_sources(self):
        self.assertTrue(verify_chat.validate_answer(self.payload, self.case))
        self.payload["answer"] = "근거 없는 설명"
        self.assertFalse(verify_chat.validate_answer(self.payload, self.case))

    def test_private_identifiers_are_rejected(self):
        self.payload["answer"] = "s3://private-bucket [1]"
        self.assertFalse(verify_chat.validate_answer(self.payload, self.case))
        self.assertTrue(verify_chat.validate_answer({"status": "insufficient_evidence", "answer": "근거 부족", "sources": []}, {
            "expected_status": "insufficient_evidence", "expected_sources": []}))

    def test_network_failure_is_not_success_or_a_sensitive_error_dump(self):
        with patch.object(verify_chat, "urlopen", side_effect=URLError("private-token")):
            result = verify_chat.verify("https://example.com/chat", self.case)
        self.assertFalse(result["passed"])
        self.assertNotIn("private-token", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
