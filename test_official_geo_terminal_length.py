#!/usr/bin/env python3
"""Tests for audited optimizer no-op handling after terminal length finishes."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from run_official_geo_qwen_reproduction import request_chat


class FakeResponse:
    status_code = 200
    text = ""

    def json(self):
        return {
            "choices": [
                {
                    "message": {"content": "partial repeated optimizer output"},
                    "finish_reason": "length",
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 32},
        }


class TerminalLengthTest(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(
            retries=1,
            timeout=5,
            adaptive_max_tokens=32,
        )
        self.call = dict(
            args=self.args,
            messages=[{"role": "user", "content": "q"}],
            temperature=0.0,
            max_tokens=32,
            n=1,
            purpose="optimizer:test",
            base_url="http://example.test/v1",
            model="test-model",
        )

    @patch("run_official_geo_qwen_reproduction.requests.post", return_value=FakeResponse())
    def test_optimizer_can_preserve_terminal_length_as_audited_noop(self, _post):
        outputs, attempts = request_chat(
            **self.call,
            return_terminal_length=True,
        )
        self.assertEqual(outputs, ["partial repeated optimizer output"])
        self.assertEqual(
            attempts[-1]["terminal_length_fallback"], "audited_optimizer_noop"
        )
        self.assertEqual(attempts[-1]["finish_reasons"], ["length"])

    @patch("run_official_geo_qwen_reproduction.requests.post", return_value=FakeResponse())
    def test_answer_path_keeps_terminal_length_fatal(self, _post):
        with self.assertRaises(RuntimeError):
            request_chat(**self.call)


if __name__ == "__main__":
    unittest.main()
