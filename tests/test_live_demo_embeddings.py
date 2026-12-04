"""Tests for real log embedding and semantic relevance ranking."""

import json
import asyncio
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import AsyncMock, MagicMock, patch

from agents.gemini_client import embed_texts_sync
from live_demo.run_agents_on_crash import rank_log_lines, triage_live_crash


class TestLiveDemoEmbeddings(unittest.TestCase):
    def test_batch_embedding_request_returns_vectors(self):
        response = MagicMock()
        response.read.return_value = json.dumps({
            "embeddings": [
                {"values": [1.0, 0.0]},
                {"values": [0.0, 1.0]}
            ]
        }).encode("utf-8")
        response.__enter__.return_value = response

        with patch("agents.gemini_client._get_ordered_api_keys", return_value=["test-key"]):
            with patch("agents.gemini_client.urllib.request.urlopen", return_value=response) as urlopen:
                vectors = embed_texts_sync(
                    ["incident query", "log line"],
                    task_types=["RETRIEVAL_QUERY", "RETRIEVAL_DOCUMENT"]
                )

        self.assertEqual(vectors, [[1.0, 0.0], [0.0, 1.0]])
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["requests"][0]["taskType"], "RETRIEVAL_QUERY")
        self.assertEqual(payload["requests"][1]["content"]["parts"][0]["text"], "log line")

    def test_rank_log_lines_orders_by_cosine_similarity(self):
        ranked = rank_log_lines(
            ["unrelated", "checkout timed out"],
            [1.0, 0.0],
            [[0.0, 1.0], [0.8, 0.6]]
        )

        self.assertEqual(ranked[0][0], "checkout timed out")
        self.assertAlmostEqual(ranked[0][1], 0.8)
        self.assertEqual(ranked[1][0], "unrelated")
        self.assertAlmostEqual(ranked[1][1], 0.0)

    def test_triage_passes_embedding_ranked_logs_to_agents(self):
        log_lines = [
            "checkout exception",
            "noise 1",
            "noise 2",
            "noise 3",
            "noise 4",
            "noise 5"
        ]
        embedding_result = [[1.0, 0.0]] + [
            [1.0, 0.0],
            [0.0, 1.0],
            [0.0, 1.0],
            [0.0, 1.0],
            [0.0, 1.0],
            [0.0, 1.0]
        ]

        with patch(
            "live_demo.run_agents_on_crash.read_latest_crash_logs",
            return_value="\n".join(log_lines)
        ):
            with patch(
                "live_demo.run_agents_on_crash.embed_texts_async",
                new_callable=AsyncMock,
                return_value=embedding_result
            ):
                with patch("live_demo.run_agents_on_crash.AsyncAgentOrchestrator") as orchestrator_type:
                    orchestrator = orchestrator_type.return_value
                    orchestrator.execute_concurrent = AsyncMock(
                        return_value=([], {"report": "summary"}, 0.1)
                    )
                    with redirect_stdout(io.StringIO()):
                        asyncio.run(triage_live_crash())

        task = orchestrator.execute_concurrent.await_args.args[0]
        prioritized_context = task.split("Complete log extract:", 1)[0]
        self.assertIn("checkout exception", prioritized_context)
        self.assertNotIn("noise 5", prioritized_context)


if __name__ == "__main__":
    unittest.main()
