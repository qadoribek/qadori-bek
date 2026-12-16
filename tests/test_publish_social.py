import json
import os
import unittest
from unittest.mock import patch

from scripts import publish_social


VALID_CONTENT = {
    "headline": "Football Is Better Together",
    "visual_text": "A little Barça spirit, a lot of love for the game.",
    "instagram_caption": "Football brings us together. #Football #Barcelona",
    "tiktok_title": "A little Barça spirit",
    "youtube_title": "A little Barça spirit",
    "youtube_description": "A short, original football thought.",
}


class GenerateContentTests(unittest.TestCase):
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(
        publish_social,
        "request_json",
        return_value={
            "choices": [{"message": {"content": json.dumps(VALID_CONTENT)}}]
        },
    )
    def test_returns_all_required_content_fields(self, request_json):
        self.assertEqual(publish_social.generate_content(), VALID_CONTENT)
        request_json.assert_called_once()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(
        publish_social,
        "request_json",
        return_value={
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {**VALID_CONTENT, "headline": "Too many words " * 4}
                        )
                    }
                }
            ]
        },
    )
    def test_rejects_overlong_visual_copy(self, _request_json):
        with self.assertRaisesRegex(RuntimeError, "exceeded the configured limits"):
            publish_social.generate_content()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(
        publish_social,
        "request_json",
        return_value={"choices": [{"message": {"content": '{"headline": "Incomplete"}'}}]},
    )
    def test_rejects_incomplete_content(self, _request_json):
        with self.assertRaisesRegex(RuntimeError, "missing required fields"):
            publish_social.generate_content()


if __name__ == "__main__":
    unittest.main()
