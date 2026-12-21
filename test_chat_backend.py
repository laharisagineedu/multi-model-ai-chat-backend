import asyncio
import unittest
from chat_backend import (
    ConfigurationError, Conversation, FixtureProvider, ProviderError,
    collect_stream, create_provider, inspect_configuration, normalize_response,
    safe_reply, validate_provider_name,
)

class ChatBackendTests(unittest.TestCase):
    def test_valid_text_fixture(self):
        result = safe_reply(FixtureProvider("A useful answer"), "hello")
        self.assertEqual((result.text, result.status), ("A useful answer", "ok"))

    def test_empty_text_fixture(self):
        result = normalize_response("   ", "demo")
        self.assertEqual(result.status, "empty")
        self.assertTrue(result.text)

    def test_exception_fixture_is_normalized(self):
        result = safe_reply(FixtureProvider(), "__raise__")
        self.assertEqual(result.status, "error")
        self.assertIn("Simulated provider exception", result.text)

    def test_unknown_provider_rejected(self):
        with self.assertRaises(ProviderError):
            validate_provider_name("not-a-provider")

    def test_provider_name_whitespace_and_case(self):
        self.assertEqual(validate_provider_name("  DEMO "), "demo")

    def test_missing_openai_key_fails_locally(self):
        with self.assertRaisesRegex(ConfigurationError, "OPENAI_API_KEY"):
            inspect_configuration("openai", {})

    def test_missing_gemini_key_fails_locally(self):
        with self.assertRaisesRegex(ConfigurationError, "GEMINI_API_KEY"):
            inspect_configuration("gemini", {})

    def test_config_present(self):
        config = inspect_configuration("openai", {"OPENAI_API_KEY": "test-key"})
        self.assertEqual(config["api_key"], "test-key")

    def test_two_conversations_are_independent(self):
        first = Conversation("c1")
        second = Conversation("c2")
        first.add("user", "first conversation")
        second.add("user", "second conversation")
        first.add("assistant", "first reply")
        self.assertEqual(len(first.messages), 2)
        self.assertEqual(len(second.messages), 1)
        self.assertNotEqual(first.messages, second.messages)

    def test_conversation_rejects_invalid_role(self):
        with self.assertRaises(ValueError):
            Conversation("c3").add("admin", "not allowed")

    def test_stream_combines_three_chunks(self):
        result = asyncio.run(collect_stream(["Good", " morning", "!"]))
        self.assertEqual(result, "Good morning!")

    def test_interrupted_stream_raises(self):
        with self.assertRaises(ConnectionError):
            asyncio.run(collect_stream(["A", "B", "C"], interrupt_after=2))

    def test_single_chunk_stream(self):
        self.assertEqual(asyncio.run(collect_stream(["only"])), "only")

    def test_empty_prompt_result_contract(self):
        result = normalize_response(None, "demo")
        self.assertEqual(result.status, "empty")

    def test_duplicate_messages_are_preserved_in_order(self):
        conversation = Conversation("c4")
        conversation.add("user", "same")
        conversation.add("user", "same")
        self.assertEqual(len(conversation.messages), 2)

if __name__ == "__main__":
    unittest.main()
