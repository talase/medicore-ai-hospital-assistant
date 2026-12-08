import io
import json
import os
import unittest
from unittest.mock import patch
from urllib import error

from backend.llm import generate_answer


PUBLIC_CONTEXT = [
    "Dr. Ahmed — Dermatology",
    "Patients can request appointments through the MediCore website chat assistant.",
]


class MockResponse(io.BytesIO):
    status = 200


class GeminiLLMTests(unittest.TestCase):
    def test_independent_public_hospital_question(self):
        response = MockResponse(json.dumps({
            "candidates": [{
                "content": {"parts": [{"text": "Dr. Ahmed is in Dermatology."}]}
            }]
        }).encode("utf-8"))

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-2.5-flash-lite"}), \
             patch("backend.llm.request.urlopen", return_value=response):
            answer = generate_answer("Who is a dermatologist?", PUBLIC_CONTEXT)

        self.assertEqual(answer, "Dr. Ahmed is in Dermatology.")

    def test_missing_api_key_uses_retrieved_fallback(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch("backend.llm.request.urlopen") as urlopen:
            answer = generate_answer("Who is a dermatologist?", PUBLIC_CONTEXT)

        self.assertIn("Dr. Ahmed", answer)
        urlopen.assert_not_called()

    def test_http_error_uses_retrieved_fallback(self):
        http_error = error.HTTPError(
            "https://example.test", 429, "Too Many Requests", {}, None
        )
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
             patch("backend.llm.request.urlopen", side_effect=http_error):
            answer = generate_answer("Who is a dermatologist?", PUBLIC_CONTEXT)

        self.assertIn("Dr. Ahmed", answer)

    def test_network_error_uses_retrieved_fallback(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
             patch("backend.llm.request.urlopen", side_effect=error.URLError("offline")):
            answer = generate_answer("Who is a dermatologist?", PUBLIC_CONTEXT)

        self.assertIn("Dr. Ahmed", answer)

    def test_invalid_api_response_uses_retrieved_fallback(self):
        response = MockResponse(b'{"unexpected": true}')
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
             patch("backend.llm.request.urlopen", return_value=response):
            answer = generate_answer("Who is a dermatologist?", PUBLIC_CONTEXT)

        self.assertIn("Dr. Ahmed", answer)

    def test_empty_context_is_safe_and_does_not_call_api(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
             patch("backend.llm.request.urlopen") as urlopen:
            answer = generate_answer("What is the address?", [])

        self.assertEqual(answer, "I don't have that information in my hospital knowledge base.")
        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
