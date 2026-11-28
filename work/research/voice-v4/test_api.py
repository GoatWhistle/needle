import json
import tempfile
import unittest
from pathlib import Path

import httpx
from api import search, transcribe
from resources import ResourceCounters, parse_counters, parse_native_counters
from scoring import SearchResult


class ApiEvaluationTests(unittest.TestCase):
    def test_search_checks_the_first_visible_family_without_journaling_or_models(
        self,
    ) -> None:
        def reply(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/v1/evaluation/search")
            self.assertEqual(
                json.loads(request.content),
                {
                    "query": "Астра",
                    "engine": "smart",
                    "use_model": False,
                    "literal": False,
                },
            )
            return httpx.Response(
                200,
                json={
                    "query": "Астра",
                    "engine": "smart",
                    "groups": [{"products": [{"family_id": 10}]}],
                    "trace": {"model_mode": "rules", "model_calls": 0},
                },
            )

        with httpx.Client(
            base_url="http://localhost", transport=httpx.MockTransport(reply)
        ) as client:
            self.assertEqual(search(client, "Астра"), SearchResult(200, 10))

    def test_upload_keeps_no_speech_distinct_from_a_success(self) -> None:
        def reply(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/v1/speech/transcriptions")
            self.assertIn(b'name="audio"; filename="q01.webm"', request.content)
            self.assertIn(b"Content-Type: audio/webm", request.content)
            self.assertIn(b"clip bytes", request.content)
            return httpx.Response(422, json={"code": "no_speech"})

        with (
            tempfile.TemporaryDirectory() as directory,
            httpx.Client(
                base_url="http://localhost", transport=httpx.MockTransport(reply)
            ) as client,
        ):
            clip = Path(directory) / "q01.webm"
            clip.write_bytes(b"clip bytes")
            outcome = transcribe(client, clip)

        self.assertEqual((outcome.status, outcome.code), (422, "no_speech"))

    def test_extracts_cpu_microseconds_process_rss_kib_and_cgroup_bytes(self) -> None:
        counters = parse_counters(
            "usage_usec 150212\nuser_usec 148242\nVmHWM:\t 190878 kB\n"
            "VmRSS:\t155672 kB\n400000001\n"
        )
        self.assertEqual(counters, ResourceCounters(150212, 155672, 190878, 400000001))

    def test_native_ps_counters_measure_cumulative_cpu_and_only_current_rss(
        self,
    ) -> None:
        self.assertEqual(
            parse_native_counters(" 0:12.34  155672"),
            ResourceCounters(12_340_000, 155672, None, None),
        )
        self.assertEqual(
            parse_native_counters("1:02:03.45 70"),
            ResourceCounters(3_723_450_000, 70, None, None),
        )

    def test_invalid_native_process_counters_fail_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, "macOS speech process counters"):
            parse_native_counters("")
