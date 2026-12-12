import io
import json
import unittest
from unittest.mock import patch

from matching import Case, EmbeddingError, Profile, YandexEmbeddings, normalize, rank_profiles


class FixedEmbeddings:
    def embed(self, text, kind):
        return (1.0, 0.0)

    def document(self, text):
        if text.startswith("Relevant case") or text.startswith("Excluded"):
            return (1.0, 0.0)
        if text.startswith("Similar profile"):
            return normalize((0.8, 0.6))
        return (0.0, 1.0)


class MatchingTests(unittest.TestCase):
    def test_combines_best_case_and_skills_after_hard_filter(self):
        profiles = [
            Profile("case", "Case", "Team", "Generic profile", ("python", "sql"), (Case("Relevant case", "Ticket routing"),)),
            Profile("profile", "Profile", "Solo", "Similar profile", ("python",)),
            Profile("excluded", "Excluded", "Solo", "Excluded", ("sql",)),
            Profile("unrelated", "Unrelated", "Team", "Unrelated", ("python", "sql")),
        ]
        matches, mode = rank_profiles("Route support tickets", ["python"], ["sql"], profiles, FixedEmbeddings())
        self.assertEqual(mode, "semantic")
        self.assertEqual([match.profile.id for match in matches], ["case", "profile"])
        self.assertAlmostEqual(matches[0].score, 1)
        self.assertAlmostEqual(matches[1].score, 0.56)
        self.assertEqual(matches[0].case.title, "Relevant case")

    def test_outage_falls_back_and_never_pads_results(self):
        profiles = [Profile(str(index), "Candidate", "Team", "Python", ("python",)) for index in range(5)]
        profiles.append(Profile("unrelated", "Other", "Team", "SQL", ("sql",)))
        with patch.object(FixedEmbeddings, "embed", side_effect=EmbeddingError("HTTP 503")), self.assertLogs("matching", "WARNING"):
            matches, mode = rank_profiles("Python", [], ["python"], profiles, FixedEmbeddings())
        self.assertEqual(mode, "skills_unavailable")
        self.assertEqual([match.profile.id for match in matches], ["0", "1", "2"])
        self.assertEqual(rank_profiles("Unknown", [], [], profiles), ([], "skills"))

    def test_yandex_requests_query_and_document_vectors_and_caches_document(self):
        response = json.dumps({"embedding": ["2"] + ["0"] * 255}).encode()
        client = YandexEmbeddings("test-folder", "test-key")
        with patch("matching.urlopen", side_effect=lambda *args, **kwargs: io.BytesIO(response)) as send:
            self.assertEqual(client.embed("two\nwords", "query")[0], 1.0)
            client.document("test portfolio")
            client.document("test portfolio")
        self.assertEqual(send.call_count, 2)
        requests = [call.args[0] for call in send.call_args_list]
        self.assertEqual(requests[0].get_header("Authorization"), "Bearer test-key")
        self.assertEqual(json.loads(requests[0].data), {"modelUri": "emb://test-folder/text-search-query/latest", "text": "two words"})
        self.assertEqual(json.loads(requests[1].data)["modelUri"], "emb://test-folder/text-search-doc/latest")

    def test_invalid_api_response_is_recoverable(self):
        with patch("matching.urlopen", return_value=io.BytesIO(b'{"embedding": [0]}')):
            with self.assertRaises(EmbeddingError):
                YandexEmbeddings("test-folder", "test-key").embed("task", "query")
