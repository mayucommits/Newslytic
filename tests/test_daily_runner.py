import os
import unittest
from unittest.mock import patch

from app.daily_runner import _max_digests_per_run
import app.agent.gemini_client as gemini_client


class DailyRunnerTests(unittest.TestCase):
    def test_free_tier_default_is_ten_digests(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_max_digests_per_run(), 10)

    def test_rejects_non_positive_limit(self):
        with patch.dict(os.environ, {"MAX_DIGESTS_PER_RUN": "0"}, clear=True):
            with self.assertRaises(RuntimeError):
                _max_digests_per_run()

    def test_gemini_rate_limiter_waits_between_requests(self):
        gemini_client._last_request_at = 100.0
        with patch.dict(os.environ, {"GEMINI_MIN_REQUEST_INTERVAL_SECONDS": "13"}, clear=False), \
             patch("app.agent.gemini_client.time.monotonic", side_effect=[105.0, 118.0]), \
             patch("app.agent.gemini_client.time.sleep") as sleep:
            gemini_client._wait_for_rate_limit()

        sleep.assert_called_once_with(8.0)
        self.assertEqual(gemini_client._last_request_at, 118.0)


if __name__ == "__main__":
    unittest.main()
