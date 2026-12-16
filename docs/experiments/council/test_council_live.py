import http.client
import json
import unittest
import urllib.error

from opensocrates.cli.council_live import collect


class LiveCouncilTest(unittest.TestCase):
    def setUp(self):
        self.data = {
            "schema_version": "1",
            "question": "Is the demo public?",
            "claims": [{"id": "c1", "text": "The demo is public."}],
        }
        self.models = ["openai=example-openai", "claude=example-anthropic", "gemini=example-google"]
        self.keys = {
            "OPENAI_API_KEY": "synthetic-openai",
            "ANTHROPIC_API_KEY": "synthetic-anthropic",
            "GEMINI_API_KEY": "synthetic-gemini",
        }

    def test_three_independent_calls_with_no_tools(self):
        seen = {}
        vote = {"votes": [{"claim_id": "c1", "verdict": "disagree"}]}
        answers = {
            "api.openai.com": json.dumps({"answer": "OpenAI-only answer", **vote}),
            "api.anthropic.com": json.dumps({"answer": "Claude-only answer", **vote}),
            "generativelanguage.googleapis.com": json.dumps(
                {"answer": "Gemini-only answer", **vote}
            ),
        }

        def send(request):
            host = request.host
            body = json.loads(request.data)
            seen[host] = (body, {key.lower(): val for key, val in request.header_items()})
            text = answers[host]
            if host == "api.openai.com":
                return json.dumps(
                    {
                        "status": "completed",
                        "output": [
                            {"type": "message", "content": [{"type": "output_text", "text": text}]}
                        ],
                    }
                ).encode()
            if host == "api.anthropic.com":
                return json.dumps(
                    {
                        "stop_reason": "end_turn",
                        "content": [
                            {"type": "text", "text": text},
                        ],
                    }
                ).encode()
            return json.dumps(
                {
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {
                                "parts": [
                                    {"text": text},
                                ]
                            },
                        }
                    ]
                }
            ).encode()

        result = collect(self.data, self.models, self.keys, send)
        self.assertEqual(result["available_providers"], ["claude", "gemini", "openai"])
        self.assertEqual(result["claims"][0]["status"], "shared_rejection")
        self.assertEqual(len(result["answers"]), 3)
        messages = []
        for host, (body, headers) in seen.items():
            self.assertNotIn("tools", body)
            transcript = json.dumps(body)
            self.assertNotIn("only answer", transcript)
            self.assertNotIn("synthetic-", transcript)
            self.assertEqual(sum("synthetic-" in x for x in headers.values()), 1)
            if host == "api.openai.com":
                self.assertFalse(body["store"])
                self.assertIn("JSON", body["input"].split("\n", 1)[0])
                messages.append(body["input"].split("\n", 1)[1])
            elif host == "api.anthropic.com":
                messages.append(body["messages"][0]["content"])
            else:
                messages.append(body["contents"][0]["parts"][0]["text"])
        self.assertEqual(len(set(messages)), 1)
        self.assertEqual(json.loads(messages[0])["question"], self.data["question"])

    def test_two_selected_voters_are_the_whole_panel(self):
        reply = json.dumps({"answer": "No.", "votes": [{"claim_id": "c1", "verdict": "disagree"}]})

        def send(request):
            if request.host == "api.openai.com":
                return json.dumps(
                    {
                        "status": "completed",
                        "output": [
                            {"type": "message", "content": [{"type": "output_text", "text": reply}]}
                        ],
                    }
                ).encode()
            return json.dumps(
                {
                    "stop_reason": "end_turn",
                    "content": [
                        {"type": "text", "text": reply},
                    ],
                }
            ).encode()

        result = collect(self.data, self.models[:2], self.keys, send)
        self.assertEqual(result["missing_providers"], [])
        self.assertEqual(result["provider_status"]["gemini"], "not_selected")
        self.assertEqual(result["claims"][0]["configured_providers"], 2)
        self.assertEqual(result["claims"][0]["substantive_vote_count"], 2)
        self.assertEqual(result["claims"][0]["vote_scope"], "all_providers")

    def test_rate_limit_distinct_from_bad_key(self):
        def send(request):
            code = 429 if request.host == "api.openai.com" else 403
            raise urllib.error.HTTPError(request.full_url, code, "", {}, None)

        result = collect(self.data, self.models[:2], self.keys, send)
        self.assertEqual(result["provider_status"]["openai"], "rate_limited")
        self.assertEqual(result["provider_status"]["claude"], "not_authorized")

    def test_bad_model_id_does_not_load_endpoint(self):
        with self.assertRaises(ValueError):
            collect(self.data, ["openai=example", "gemini=../../outside"], self.keys, self.fail)

    def test_missing_credentials_and_partial_transport_failure(self):
        def send(request):
            if request.host == "api.openai.com":
                raise TimeoutError("do not print synthetic secret")
            raise urllib.error.HTTPError(request.full_url, 403, "do not print", {}, None)

        result = collect(
            self.data,
            self.models,
            {k: v for k, v in self.keys.items() if "GEMINI" not in k},
            send,
        )
        self.assertEqual(
            result["provider_status"],
            {
                "claude": "not_authorized",
                "openai": "timed_out",
                "gemini": "missing_credentials",
            },
        )
        self.assertEqual(result["claims"][0]["status"], "insufficient_quorum")
        self.assertNotIn("do not print", json.dumps(result))

    def test_one_credential_does_not_spend_budget(self):
        result = collect(
            self.data,
            self.models,
            {"OPENAI_API_KEY": "synthetic"},
            self.fail,
        )
        self.assertEqual(result["provider_status"]["openai"], "not_run")
        self.assertEqual(result["claims"][0]["status"], "insufficient_quorum")

    def test_truncated_transport_isolated(self):
        def send(request):
            raise http.client.IncompleteRead(b"fake private body", None)

        result = collect(self.data, self.models[:2], self.keys, send)
        self.assertEqual(result["provider_status"]["openai"], "failed")
        self.assertNotIn("private body", json.dumps(result))

    def test_malformed_response_isolated(self):
        def send(request):
            if request.host == "api.openai.com":
                return b'{"status":"completed","output":[42]}'
            return b'{"stop_reason":"end_turn","content":[{"type":"text","text":"not JSON"}]}'

        result = collect(self.data, self.models[:2], self.keys, send)
        self.assertEqual(
            result["provider_status"],
            {
                "claude": "failed",
                "openai": "failed",
                "gemini": "not_selected",
            },
        )
