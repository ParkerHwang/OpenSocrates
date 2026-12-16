import copy
import io
import json
import unicodedata
import unittest
from pathlib import Path

from opensocrates.cli.main import main


class CouncilTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def run_input(self, data):
        output = io.StringIO()
        rc = main(["council"], stdin=io.StringIO(json.dumps(data)), stdout=output)
        return rc, json.loads(output.getvalue())

    def test_same_wrong_source_is_not_support(self):
        rc, result = self.run_input(self.data)
        self.assertEqual(rc, 0)
        claim = result["claims"][0]
        self.assertEqual(claim["status"], "agreement_with_matched_quotes_support_unverified")
        self.assertEqual(claim["matched_source_ids"], ["notes"])
        self.assertEqual(result["missing_providers"], ["gemini"])
        self.assertEqual(result["provider_status"]["gemini"], "timed_out")
        self.assertEqual(len(claim["agree"]), 2)
        self.assertEqual(claim["vote_scope"], "responding_voters")
        self.assertEqual(claim["substantive_vote_count"], 2)
        self.assertEqual(claim["configured_providers"], 3)
        self.assertTrue(claim["quorum_met"])

    def test_unmatched_quotes_are_not_evidence(self):
        self.data["sources"] = []
        _, result = self.run_input(self.data)
        self.assertEqual(result["claims"][0]["status"], "agreement_without_matched_quotes")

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

    def test_duplicate_object_key_rejected(self):
        data = io.StringIO('{"schema_version":"1","schema_version":"1"}')
        self.assertEqual(main(["council"], stdin=data, stdout=io.StringIO()), 2)

    def test_oversized_input_rejected(self):
        self.assertEqual(self.run_input({"noise": "x" * (128 * 1024)})[0], 2)


if __name__ == "__main__":
    unittest.main()
