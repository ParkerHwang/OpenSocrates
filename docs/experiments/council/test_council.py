import copy
import io
import json
import unicodedata
import unittest
from pathlib import Path
from unittest.mock import patch

from opensocrates.cli.council import MAX_INPUT
from opensocrates.cli.main import main


class CouncilTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def run_raw(self, data):
        output = io.StringIO()
        rc = main(["council"], stdin=io.StringIO(data), stdout=output)
        return rc, json.loads(output.getvalue())

    def run_input(self, data):
        return self.run_raw(json.dumps(data))

    def test_same_wrong_source_is_not_support(self):
        rc, result = self.run_input(self.data)
        self.assertEqual(rc, 0)
        claim = result["claims"][0]
        self.assertEqual(claim["status"], "agreement_all_votes_matched_quotes_support_unverified")
        self.assertEqual(claim["matched_by"], ["claude", "codex"])
        self.assertEqual(claim["matched_source_ids"], ["notes"])
        self.assertEqual(result["missing_providers"], ["gemini"])
        self.assertEqual(result["provider_status"]["gemini"], "timed_out")
        self.assertEqual(len(claim["agree"]), 2)
        self.assertEqual(claim["vote_scope"], "responding_voters")
        self.assertEqual(claim["substantive_vote_count"], 2)
        self.assertEqual(claim["configured_providers"], 3)
        self.assertTrue(claim["quorum_met"])

    def test_public_demo_distinguishes_agreement_dissent_and_missing(self):
        data = json.loads(Path(__file__).with_name("two-seat-demo.json").read_text())
        rc, result = self.run_input(data)
        self.assertEqual(rc, 0)
        claims = {claim["claim_id"]: claim for claim in result["claims"]}
        self.assertEqual(
            claims["public"]["status"], "agreement_all_votes_matched_quotes_support_unverified"
        )
        self.assertEqual(claims["public"]["matched_source_ids"], ["access"])
        self.assertEqual(claims["ready"]["status"], "split")
        self.assertEqual(claims["weekend"]["status"], "insufficient_quorum")
        self.assertEqual(result["provider_status"]["gemini"], "not_selected")

    def test_unmatched_quotes_are_not_evidence(self):
        self.data["sources"] = []
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["status"], "agreement_without_matched_quotes")
        self.assertEqual(result["claims"][0]["matched_by"], [])

    def test_some_agreeing_votes_are_not_all_agreeing_votes(self):
        for selected in (False, True):
            with self.subTest(selected=selected):
                sample = copy.deepcopy(self.data)
                if selected:
                    sample["panel"] = ["claude", "codex"]
                    sample.pop("unavailable")
                sample["answers"][1]["votes"][0].pop("citations")
                rc, result = self.run_input(sample)
                self.assertEqual(rc, 0)
                claim = result["claims"][0]
                self.assertEqual(
                    claim["status"], "agreement_partial_matched_quotes_support_unverified"
                )
                self.assertEqual(claim["matched_by"], ["codex"])
                self.assertEqual(claim["matched_source_ids"], ["notes"])
                self.assertEqual(claim["substantive_vote_count"], 2)
                self.assertEqual(claim["missing"], [] if selected else ["gemini"])
                self.assertEqual(
                    result["provider_status"]["gemini"], "not_selected" if selected else "timed_out"
                )
                sample["answers"][0]["votes"][0].pop("citations")
                _, result = self.run_input(sample)
                claim = result["claims"][0]
                self.assertEqual(claim["status"], "agreement_without_matched_quotes")
                self.assertEqual(claim["matched_by"], [])

    def test_dissent_stops_unanimity(self):
        self.data["answers"][1]["votes"][0]["verdict"] = "disagree"
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["status"], "split")

    def test_missing_and_abstention_are_not_votes(self):
        for votes in ([], [{"claim_id": "release", "verdict": "abstain"}]):
            with self.subTest(votes=votes):
                self.data["answers"][1]["votes"] = votes
                _, result = self.run_input(self.data)
                self.assertEqual(result["claims"][0]["status"], "insufficient_quorum")

    def test_shared_rejection(self):
        for answer in self.data["answers"]:
            answer["votes"][0]["verdict"] = "disagree"
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["status"], "shared_rejection")

    def test_claim_restatement_without_source_does_not_count(self):
        claim = self.data["claims"][0]["text"]
        for answer in self.data["answers"]:
            answer["votes"][0]["citations"][0]["quote"] = claim
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["status"], "agreement_without_matched_quotes")

    def test_unicode_normalization_matches_korean_quotes(self):
        quote = "데모는 로컬에서만 실행"
        self.data["sources"][0]["text"] = quote
        for item in self.data["answers"]:
            item["votes"][0]["citations"][0]["quote"] = unicodedata.normalize("NFD", quote)
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["matched_source_ids"], ["notes"])

    def test_normalized_line_wrap_keeps_word_boundaries(self):
        self.data["sources"][0]["text"] = "The demo runs on\n  localhost\t only."
        _, result = self.run_input(self.data)
        claim = result["claims"][0]
        self.assertEqual(claim["matched_by"], ["claude", "codex"])
        self.data["answers"][1]["votes"][0]["citations"][0]["quote"] = (
            "The demo runs onlocalhost only."
        )
        _, result = self.run_input(self.data)
        claim = result["claims"][0]
        self.assertEqual(claim["matched_by"], ["codex"])
        self.assertEqual(claim["citation_issues"]["claude"], {"quote_not_found": 1})

    def test_unknown_top_level_and_nested_fields_rejected(self):
        sample = copy.deepcopy(self.data)
        sample["unused"] = "unknown"
        self.assertEqual(self.run_input(sample)[0], 2)
        self.data["answers"][0]["votes"][0]["unknown"] = True
        self.assertEqual(self.run_input(self.data)[0], 2)

    def test_full_panel_and_short_quote(self):
        template = copy.deepcopy(self.data["answers"][0])
        template["provider"] = "gemini"
        self.data.pop("unavailable")
        self.data["answers"].append(template)
        for answer in self.data["answers"]:
            answer["votes"][0]["citations"][0]["quote"] = "T"
        _, result = self.run_input(self.data)
        claim = result["claims"][0]
        self.assertEqual(claim["vote_scope"], "all_providers")
        self.assertEqual(claim["substantive_vote_count"], 3)
        self.assertEqual(claim["status"], "agreement_without_matched_quotes")
        self.assertEqual(claim["citation_issues"]["gemini"], {"quote_too_short": 1})

    def test_citation_issues_distinguish_unknown_source_and_quote_not_found(self):
        self.data["answers"][0]["votes"][0]["citations"][0]["source_id"] = "unknown"
        self.data["answers"][1]["votes"][0]["citations"][0]["quote"] = "Unrelated exact text."
        _, result = self.run_input(self.data)
        self.assertEqual(
            result["claims"][0]["citation_issues"],
            {
                "codex": {"unknown_source": 1},
                "claude": {"quote_not_found": 1},
            },
        )

    def test_selected_panel_excludes_unselected_provider(self):
        self.data["panel"] = ["codex", "claude"]
        self.data.pop("unavailable")
        rc, result = self.run_input(self.data)
        self.assertEqual(rc, 0)
        self.assertEqual(result["provider_status"]["gemini"], "not_selected")
        self.assertEqual(result["missing_providers"], [])
        self.assertEqual(result["claims"][0]["missing"], [])
        self.assertEqual(result["claims"][0]["configured_providers"], 2)
        self.assertEqual(result["claims"][0]["vote_scope"], "all_providers")
        self.assertEqual(
            result["claims"][0]["status"], "agreement_all_votes_matched_quotes_support_unverified"
        )
        self.assertEqual(result["claims"][0]["matched_by"], ["claude", "codex"])

    def test_panel_unavailable_and_per_claim_missing_are_distinct(self):
        self.data["panel"] = ["codex", "claude"]
        self.data["unavailable"] = {}
        self.data["answers"][1]["votes"] = []
        _, result = self.run_input(self.data)
        self.assertEqual(result["provider_status"]["claude"], "responded")
        self.assertEqual(result["claims"][0]["missing"], ["claude"])
        self.assertEqual(result["claims"][0]["status"], "insufficient_quorum")
        self.assertEqual(result["claims"][0]["matched_by"], ["codex"])
        self.data["answers"].pop()
        self.data["unavailable"]["claude"] = "timed_out"
        _, result = self.run_input(self.data)
        self.assertEqual(result["provider_status"]["claude"], "timed_out")
        self.assertEqual(result["missing_providers"], ["claude"])
        self.assertIn("claude", result["claims"][0]["missing"])

    def test_invalid_panel_and_unselected_activity_are_rejected(self):
        self.data.pop("unavailable")
        for panel in (["codex"], ["codex", "codex"], ["codex", "other"], {"codex": True}, None):
            with self.subTest(panel=panel):
                self.assertEqual(self.run_input(self.data | {"panel": panel})[0], 2)
        self.assertEqual(self.run_input(self.data | {"panel": ["codex", "gemini"]})[0], 2)
        self.data["panel"] = ["codex", "claude"]
        self.data["unavailable"] = {"gemini": "timed_out"}
        self.assertEqual(self.run_input(self.data)[0], 2)

    def test_offline_path_does_not_start_processes_or_open_sockets(self):
        with (
            patch("subprocess.Popen", side_effect=AssertionError("subprocess forbidden")),
            patch("socket.socket", side_effect=AssertionError("socket forbidden")),
            patch("socket.create_connection", side_effect=AssertionError("connection forbidden")),
            patch("builtins.open", side_effect=AssertionError("file open forbidden")),
        ):
            rc, result = self.run_input(self.data)
        self.assertEqual(rc, 0)
        self.assertEqual(result["mode"], "offline")

    def test_unknown_claim_rejected(self):
        self.data["answers"][0]["votes"][0]["claim_id"] = "unknown"
        self.assertEqual(self.run_input(self.data)[0], 2)

    def test_duplicate_provider_rejected(self):
        self.data["answers"].append(copy.deepcopy(self.data["answers"][0]))
        rc, result = self.run_input(self.data)
        self.assertEqual(rc, 2)
        self.assertEqual(result["error_code"], "invalid_council_input")

    def test_answer_cannot_also_be_declared_missing(self):
        self.data["unavailable"]["codex"] = "timed_out"
        self.assertEqual(self.run_input(self.data)[0], 2)

    def test_duplicate_object_key_rejected_in_valid_packet(self):
        raw = json.dumps(self.data, separators=(",", ":"))
        self.assertEqual(self.run_raw(raw)[0], 0)
        for old, new in (
            ('"schema_version":"1"', '"schema_version":"1","schema_version":"1"'),
            ('"verdict":"agree"', '"verdict":"agree","verdict":"agree"'),
        ):
            with self.subTest(field=old):
                both = raw.replace(old, new, 1)
                self.assertNotEqual(both, raw)
                self.assertEqual(self.run_raw(both)[0], 2)

    def test_valid_packet_at_exact_byte_cap_and_one_over(self):
        self.data["sources"].extend({"id": f"filler{i}", "text": "x" * 8192} for i in range(15))
        last = {"id": "end", "text": "x"}
        self.data["sources"].append(last)
        raw = json.dumps(self.data, separators=(",", ":"), ensure_ascii=False)
        last["text"] += "x" * (MAX_INPUT - len(raw.encode("utf-8")))
        raw = json.dumps(self.data, separators=(",", ":"), ensure_ascii=False)
        self.assertEqual(len(raw.encode("utf-8")), MAX_INPUT)
        self.assertEqual(self.run_raw(raw)[0], 0)
        # JSON permits trailing whitespace; this fails only because of the byte cap.
        self.assertEqual(json.loads(raw + " "), self.data)
        self.assertEqual(self.run_raw(raw + " ")[0], 2)

    def test_wire_crlf_bytes_count_even_with_text_input_wrapper(self):
        self.data["sources"].extend({"id": f"line{i}", "text": "y" * 8192} for i in range(15))
        end = {"id": "tail", "text": "y"}
        self.data["sources"].append(end)
        wire = json.dumps(self.data, indent=2).replace("\n", "\r\n").encode()
        end["text"] += "y" * (MAX_INPUT - len(wire))
        wire = json.dumps(self.data, indent=2).replace("\n", "\r\n").encode()
        self.assertEqual(len(wire), MAX_INPUT)
        for payload, expected in ((wire, 0), (wire + b" ", 2), (wire[:-1] + b"\xff", 2)):
            with self.subTest(expected=expected), io.TextIOWrapper(io.BytesIO(payload)) as stdin:
                self.assertEqual(main(["council"], stdin=stdin, stdout=io.StringIO()), expected)

    def test_wire_bytes_count_escaped_korean_before_decoding(self):
        self.data["sources"].extend({"id": f"ko{i}", "text": "한" * 8192} for i in range(3))
        raw = json.dumps(self.data, ensure_ascii=False)
        escaped = json.dumps(self.data, ensure_ascii=True)
        self.assertEqual(json.loads(raw), json.loads(escaped))
        self.assertLess(len(raw.encode("utf-8")), MAX_INPUT)
        self.assertGreater(len(escaped.encode("utf-8")), MAX_INPUT)
        self.assertEqual(self.run_raw(raw)[0], 0)
        self.assertEqual(self.run_raw(escaped)[0], 2)


if __name__ == "__main__":
    unittest.main()
