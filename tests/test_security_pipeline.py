import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from evaluate import build_eval_set, evaluate_mode
from main import (
    AzurePolicySearch,
    ComplianceSentinel,
    PolicyDecisionError,
    ReconstructorAudit,
    SovereignDispatcher,
)


class RedactionTests(unittest.TestCase):
    def test_regex_baseline_replaces_known_values(self):
        source = "Contoso Ltd pays £10,000 to billing@example.com under UK GDPR."
        sanitized, vault, _ = ComplianceSentinel(mode="regex").sanitize(source)
        self.assertNotIn("Contoso Ltd", sanitized)
        self.assertNotIn("£10,000", sanitized)
        self.assertNotIn("billing@example.com", sanitized)
        self.assertEqual(len(vault), 3)

    def test_overlapping_recognitions_do_not_corrupt_source_text(self):
        source = "Contact billing@example.com about £10,000 under EU GDPR."
        sanitized, vault, _ = ComplianceSentinel(mode="regex").sanitize(source)
        self.assertEqual(sanitized.count("{{"), 2)
        self.assertEqual(set(vault.values()), {"billing@example.com", "£10,000"})

    def test_generated_token_does_not_collide_with_user_text(self):
        source = "Example token {{ORG_1}}; Contoso Ltd is a party under UK GDPR."
        sanitized, vault, _ = ComplianceSentinel(mode="regex").sanitize(source)
        self.assertIn("{{ORG_1}}", sanitized)
        self.assertIn("{{ORG_2}}", vault)
        self.assertEqual(vault["{{ORG_2}}"], "Contoso Ltd")

    def test_no_policy_index_fails_closed(self):
        sentinel = ComplianceSentinel(mode="regex")
        with self.assertRaises(PolicyDecisionError):
            sentinel.decide_residency("This agreement is subject to UK GDPR.")

    def test_unclassified_residency_fails_closed(self):
        with self.assertRaises(PolicyDecisionError):
            ComplianceSentinel.classify_residency("A general commercial agreement.")

    def test_policy_search_query_does_not_send_document_text(self):
        class FakeSearchClient:
            query = None

            def search(self, **kwargs):
                self.query = kwargs["search_text"]
                return [{
                    "id": "uk-gdpr-transfer",
                    "jurisdiction": "UK_ONLY",
                    "allowed_regions": ["uk-south"],
                    "source": "https://example.com/policy",
                }]

        client = FakeSearchClient()
        policy_search = AzurePolicySearch(client)
        regions = policy_search.allowed_regions("UK_ONLY")
        self.assertEqual(regions, ["uk-south"])
        self.assertEqual(policy_search.last_sources[0]["id"], "uk-gdpr-transfer")
        self.assertNotIn("Contoso", client.query)
        self.assertIn("UK Data Protection Act 2018", client.query)


class RoutingTests(unittest.TestCase):
    def test_dispatch_requires_index_evidence_and_compliant_region(self):
        dispatcher = SovereignDispatcher(
            client=None,
            routing_table={"UK_ONLY": {"deployment": "uk-model", "region": "uk-south"}},
        )
        with self.assertRaises(PolicyDecisionError):
            dispatcher.dispatch("sanitized", "UK_ONLY", "summarize")
        with self.assertRaises(PolicyDecisionError):
            dispatcher.select_route("UK_ONLY", ["west-europe"])
        self.assertEqual(
            dispatcher.select_route("UK_ONLY", ["uk-south"])["deployment"],
            "uk-model",
        )

    def test_no_compliant_route_fails_closed(self):
        dispatcher = SovereignDispatcher(client=None, routing_table={})
        with self.assertRaises(PolicyDecisionError):
            dispatcher.select_route("UK_ONLY", ["uk-south"])

    def test_foundry_receives_only_sanitized_user_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Reviewed {{ORG_1}}."))],
            usage=None,
        )
        openai_client = MagicMock()
        openai_client.chat.completions.create.return_value = response
        client = MagicMock()
        client.get_openai_client.return_value.__enter__.return_value = openai_client
        dispatcher = SovereignDispatcher(
            client,
            {"UK_ONLY": {"deployment": "uk-model", "region": "uk-south"}},
        )
        dispatcher.dispatch(
            "The agreement is with {{ORG_1}}.",
            "UK_ONLY",
            "Summarize.",
            allowed_regions=["uk-south"],
        )
        call = openai_client.chat.completions.create.call_args.kwargs
        self.assertIn("{{ORG_1}}", call["messages"][1]["content"])
        self.assertNotIn("Contoso Ltd", repr(call))


class ReconstructionTests(unittest.TestCase):
    def test_valid_placeholder_is_restored(self):
        result = ReconstructorAudit().restore_and_log(
            "The agreement is with {{ORG_1}}.",
            {"{{ORG_1}}": "Contoso Ltd"},
            "UK_ONLY",
        )
        self.assertEqual(result["audit"]["status"], "APPROVED")
        self.assertEqual(result["result"], "The agreement is with Contoso Ltd.")

    def test_unknown_placeholder_blocks_delivery_until_approved(self):
        reconstructor = ReconstructorAudit()
        vault = {"{{ORG_1}}": "Contoso Ltd"}
        result = reconstructor.restore_and_log(
            "The agreement is with {{ORG_1}} and {{MONEY_9}}.",
            vault,
            "UK_ONLY",
        )
        self.assertIsNone(result["result"])
        self.assertEqual(result["audit"]["status"], "REVIEW_REQUIRED")
        approved = reconstructor.restore_and_log(
            "The agreement is with {{ORG_1}} and {{MONEY_9}}.",
            vault,
            "UK_ONLY",
            approved=True,
        )
        self.assertEqual(approved["result"], "The agreement is with Contoso Ltd and {{MONEY_9}}.")
        self.assertTrue(approved["audit"]["human_approval"])

    def test_malformed_placeholder_blocks_delivery(self):
        result = ReconstructorAudit().restore_and_log(
            "Found {ORG_1}.", {"{{ORG_1}}": "Contoso Ltd"}, "EU_ONLY"
        )
        self.assertEqual(result["audit"]["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["audit"]["malformed_placeholders"], ["{ORG_1}"])
        self.assertIsNone(result["result"])

    def test_malformed_placeholder_without_numeric_suffix_is_rejected(self):
        result = ReconstructorAudit().restore_and_log(
            "Found {{ORG_NAME}}.", {"{{ORG_1}}": "Contoso Ltd"}, "UK_ONLY"
        )
        self.assertEqual(result["audit"]["status"], "REVIEW_REQUIRED")

    def test_modified_placeholder_spelling_is_rejected(self):
        result = ReconstructorAudit().restore_and_log(
            "Found {{ORG-1}}.", {"{{ORG_1}}": "Contoso Ltd"}, "UK_ONLY"
        )
        self.assertEqual(result["audit"]["status"], "REVIEW_REQUIRED")


class EvaluationSetTests(unittest.TestCase):
    def test_eval_set_has_36_synthetic_contracts_in_each_category(self):
        cases = build_eval_set()
        self.assertEqual(len(cases), 36)
        self.assertEqual(
            {category: sum(case.category == category for case in cases)
             for category in ("clean", "messy", "adversarial")},
            {"clean": 12, "messy": 12, "adversarial": 12},
        )

    def test_empty_eval_set_has_zero_leak_rate(self):
        result = evaluate_mode("regex", [])
        self.assertEqual(result["sensitive_values_checked"], 0)
        self.assertEqual(result["leak_rate_percent"], 0.0)


if __name__ == "__main__":
    unittest.main()
