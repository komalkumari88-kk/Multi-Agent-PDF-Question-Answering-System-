"""Unit and live A2A health tests for the Multi-Agent PDF QA system."""

import unittest
import httpx

from client.main import extract_agent_text
from retrieval_agent.search import _tfidf_search

EXPECTED_AGENTS = {
    10001: "PDF Extraction Agent",
    10002: "PDF Retrieval Agent",
    10003: "PDF Answer Agent",
    10004: "PDF Coordinator Agent",
}


class TestCoreHelpers(unittest.TestCase):
    """Offline unit tests that run without starting any agent servers."""

    def test_tfidf_search_ranks_relevant_chunk_first(self):
        chunks = [
            "Experience with Python, FastAPI, Docker, and Kubernetes.",
            "Education: Bachelor of Technology in Computer Science.",
            "Hobbies include reading science fiction and hiking.",
        ]
        results = _tfidf_search("Python Docker skills", chunks, top_k=2)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["rank"], 1)
        self.assertIn("Python", results[0]["text"])
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_extract_agent_text_from_artifacts(self):
        rpc_response = {
            "jsonrpc": "2.0",
            "id": "1",
            "result": {
                "task": {
                    "status": {"state": "TASK_STATE_COMPLETED"},
                    "artifacts": [{"parts": [{"text": "Hello from agent"}]}],
                }
            },
        }
        self.assertEqual(extract_agent_text(rpc_response), "Hello from agent")


class TestLiveAgentCards(unittest.TestCase):
    """Live checks against running A2A agent servers (ports 10001-10004)."""

    def test_agent_cards_match_expected_agents(self):
        for port, expected_name in EXPECTED_AGENTS.items():
            url = f"http://127.0.0.1:{port}/.well-known/agent-card.json"
            with self.subTest(port=port, expected_name=expected_name):
                try:
                    with httpx.Client(timeout=3.0, trust_env=False) as client:
                        resp = client.get(url)
                except httpx.ConnectError:
                    self.skipTest(
                        f"Port {port} ({expected_name}) is not running. Start run.bat first."
                    )
                self.assertEqual(resp.status_code, 200, f"Unexpected status on {url}")
                card = resp.json()
                self.assertEqual(
                    card.get("name"),
                    expected_name,
                    f"Port {port} is occupied by '{card.get('name')}' instead of '{expected_name}'!",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
