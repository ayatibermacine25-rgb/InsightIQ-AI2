import json
import unittest
from unittest.mock import patch, Mock

from modules import ai_assistant


class TestGenerateResponse(unittest.TestCase):

    def test_empty_message_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.generate_response("   ")

    def test_non_string_message_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.generate_response(None)

    def test_long_message_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.generate_response("A" * 1501)

    @patch("modules.ai_assistant.call_ollama")
    def test_normal_response(self, mock_ollama):
        mock_ollama.return_value = {
            "content": "Hello! How can I help you?"
        }

        result = ai_assistant.generate_response("Hello")

        self.assertEqual(result, "Hello! How can I help you?")
        mock_ollama.assert_called_once()

    @patch("modules.ai_assistant.call_ollama")
    def test_empty_ai_response(self, mock_ollama):
        mock_ollama.return_value = {"content": ""}

        result = ai_assistant.generate_response("Hello")

        self.assertEqual(result, "I could not generate an answer.")

    @patch("modules.ai_assistant.call_ollama")
    def test_website_analysis_tool_called(self, mock_ollama):
        mock_ollama.side_effect = [
            {
                "tool_calls": [{
                    "function": {
                        "name": "analyze_website",
                        "arguments": {"url": "https://example.com"}
                    }
                }]
            },
            {"content": "Website analysis completed."}
        ]

        mock_function = Mock(return_value={"score": 90})

        with patch.dict(
            ai_assistant.AVAILABLE_FUNCTIONS,
            {"analyze_website": mock_function}
        ):
            result = ai_assistant.generate_response(
                "Analyze https://example.com"
            )

        mock_function.assert_called_once_with(
            url="https://example.com"
        )
        self.assertEqual(result, "Website analysis completed.")

    @patch("modules.ai_assistant.call_ollama")
    def test_unknown_tool_handled(self, mock_ollama):
        mock_ollama.side_effect = [
            {
                "tool_calls": [{
                    "function": {
                        "name": "unknown_tool",
                        "arguments": {}
                    }
                }]
            },
            {"content": "This tool is unavailable."}
        ]

        result = ai_assistant.generate_response("Use unknown tool")

        self.assertEqual(result, "This tool is unavailable.")

        tool_message = mock_ollama.call_args_list[1].args[0][-1]
        self.assertEqual(tool_message["role"], "tool")
        self.assertIn("not available", tool_message["content"])

    @patch("modules.ai_assistant.call_ollama")
    def test_tool_execution_error_handled(self, mock_ollama):
        mock_ollama.side_effect = [
            {
                "tool_calls": [{
                    "function": {
                        "name": "analyze_website",
                        "arguments": {"url": "https://example.com"}
                    }
                }]
            },
            {"content": "Analysis failed."}
        ]

        with patch.dict(
            ai_assistant.AVAILABLE_FUNCTIONS,
            {"analyze_website": Mock(side_effect=ValueError("Invalid URL"))}
        ):
            result = ai_assistant.generate_response("Analyze website")

        self.assertEqual(result, "Analysis failed.")

        tool_message = mock_ollama.call_args_list[1].args[0][-1]
        self.assertIn("Invalid URL", tool_message["content"])

    @patch("modules.ai_assistant.call_ollama")
    def test_maximum_tool_iterations(self, mock_ollama):
        mock_ollama.return_value = {
            "tool_calls": [{
                "function": {
                    "name": "unknown_tool",
                    "arguments": {}
                }
            }]
        }

        result = ai_assistant.generate_response("Run analysis")

        self.assertEqual(
            result,
            "I could not complete the analysis. Please try again."
        )
        self.assertEqual(mock_ollama.call_count, 3)

    @patch("modules.ai_assistant.call_ollama")
    def test_ollama_connection_error(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.ConnectionError()

        with self.assertRaisesRegex(ValueError, "Ollama is not running"):
            ai_assistant.generate_response("Hello")

    @patch("modules.ai_assistant.call_ollama")
    def test_ollama_timeout(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.Timeout()

        with self.assertRaisesRegex(ValueError, "too long"):
            ai_assistant.generate_response("Hello")

    @patch("modules.ai_assistant.call_ollama")
    def test_ollama_request_error(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.RequestException()

        with self.assertRaisesRegex(ValueError, "Unable to communicate"):
            ai_assistant.generate_response("Hello")


class TestInterpretDataset(unittest.TestCase):

    def setUp(self):
        self.context = {
            "total_rows": 10,
            "total_columns": 3,
            "numeric_summary": {
                "Age": {"mean": 30}
            }
        }

    def test_non_string_question_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.interpret_dataset(None, self.context)

    def test_empty_question_uses_default(self):
        with patch(
            "modules.ai_assistant.call_ollama",
            return_value={"content": "Dataset contains 10 rows."}
        ) as mock_ollama:
            result = ai_assistant.interpret_dataset("", self.context)

        self.assertEqual(result, "Dataset contains 10 rows.")

        messages = mock_ollama.call_args.args[0]
        self.assertIn("Analyze this dataset", messages[1]["content"])

    def test_long_question_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.interpret_dataset("A" * 1501, self.context)

    def test_invalid_context_rejected(self):
        with self.assertRaises(ValueError):
            ai_assistant.interpret_dataset("Analyze data", "invalid")

    @patch("modules.ai_assistant.call_ollama")
    def test_valid_interpretation(self, mock_ollama):
        mock_ollama.return_value = {
            "content": "The dataset contains 10 rows and 3 columns."
        }

        result = ai_assistant.interpret_dataset(
            "Describe this dataset",
            self.context
        )

        self.assertEqual(
            result,
            "The dataset contains 10 rows and 3 columns."
        )

    @patch("modules.ai_assistant.call_ollama")
    def test_dataset_context_passed_to_model(self, mock_ollama):
        mock_ollama.return_value = {"content": "Analysis completed."}

        ai_assistant.interpret_dataset("Analyze the data", self.context)

        messages = mock_ollama.call_args.args[0]
        self.assertIn('"total_rows": 10', messages[1]["content"])
        self.assertIn('"total_columns": 3', messages[1]["content"])

    @patch("modules.ai_assistant.call_ollama")
    def test_tools_disabled_for_dataset_interpretation(self, mock_ollama):
        mock_ollama.return_value = {"content": "Done."}

        ai_assistant.interpret_dataset("Analyze data", self.context)

        self.assertFalse(mock_ollama.call_args.kwargs["use_tools"])

    @patch("modules.ai_assistant.call_ollama")
    def test_empty_model_interpretation(self, mock_ollama):
        mock_ollama.return_value = {"content": ""}

        result = ai_assistant.interpret_dataset("Analyze data", self.context)

        self.assertEqual(
            result,
            "The AI could not generate an interpretation."
        )

    @patch("modules.ai_assistant.call_ollama")
    def test_interpretation_connection_error(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.ConnectionError()

        with self.assertRaisesRegex(ValueError, "Ollama is not running"):
            ai_assistant.interpret_dataset("Analyze data", self.context)

    @patch("modules.ai_assistant.call_ollama")
    def test_interpretation_timeout(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.Timeout()

        with self.assertRaisesRegex(ValueError, "too long"):
            ai_assistant.interpret_dataset("Analyze data", self.context)

    @patch("modules.ai_assistant.call_ollama")
    def test_interpretation_request_error(self, mock_ollama):
        import requests

        mock_ollama.side_effect = requests.exceptions.RequestException()

        with self.assertRaisesRegex(ValueError, "Unable to communicate"):
            ai_assistant.interpret_dataset("Analyze data", self.context)


class TestCallOllama(unittest.TestCase):

    @patch("modules.ai_assistant.requests.post")
    def test_call_ollama_payload(self, mock_post):
        mock_response = Mock()
        mock_response.json.return_value = {
            "message": {"content": "Hello"}
        }
        mock_post.return_value = mock_response

        messages = [{"role": "user", "content": "Hello"}]

        result = ai_assistant.call_ollama(messages)

        self.assertEqual(result["content"], "Hello")

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], ai_assistant.MODEL_NAME)
        self.assertEqual(payload["messages"], messages)
        self.assertIn("tools", payload)
        mock_response.raise_for_status.assert_called_once()

    @patch("modules.ai_assistant.requests.post")
    def test_call_ollama_without_tools(self, mock_post):
        mock_response = Mock()
        mock_response.json.return_value = {
            "message": {"content": "Done"}
        }
        mock_post.return_value = mock_response

        ai_assistant.call_ollama(
            [{"role": "user", "content": "Test"}],
            use_tools=False
        )

        payload = mock_post.call_args.kwargs["json"]
        self.assertNotIn("tools", payload)


if __name__ == "__main__":
    unittest.main()
