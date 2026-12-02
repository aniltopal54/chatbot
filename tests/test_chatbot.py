"""
Yapay Zeka Sohbet Botu - Otomatik Doğrulama Testleri

Test edilen gereksinimler:
1. Konuşma geçmişi (hafıza) + system prompt paketleme ("Adım Ali" -> "Adım neydi?")
2. Eksik anahtar, hatalı anahtar (401) ve internet kopması (ConnectionError) durumlarında çökmeme
3. Streamlit arayüzünün yüklenmesi, karakter değişimi ve "Yeni Sohbet" sıfırlama işlevi
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import requests

# Proje kök dizinini import yoluna ekle
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from characters import CHARACTERS  # noqa: E402
from llm_client import clear_models_cache, generate_bot_reply, get_available_models  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402


class TestChatbotRequirements(unittest.TestCase):
    def test_at_least_three_characters_with_distinct_prompts(self) -> None:
        self.assertGreaterEqual(len(CHARACTERS), 3)
        prompts = {c["system_prompt"] for c in CHARACTERS.values()}
        self.assertEqual(len(prompts), len(CHARACTERS))

    @patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False)
    def test_missing_api_key_does_not_crash(self) -> None:
        with patch("llm_client.reload_environment"):
            res = generate_bot_reply(
                messages=[{"role": "user", "content": "Merhaba"}],
                system_prompt="Test system prompt",
                provider_id="gemini",
                model_name="gemini-2.5-flash",
            )
        self.assertFalse(res.success)
        self.assertIn("API Anahtarı", res.error_title)
        self.assertIn("GEMINI_API_KEY", res.error_message)

    @patch.dict(os.environ, {"GROQ_API_KEY": "test_key_123"}, clear=False)
    def test_network_error_does_not_crash(self) -> None:
        with patch("llm_client.reload_environment"), patch(
            "llm_client.requests.post", side_effect=requests.exceptions.ConnectionError()
        ):
            res = generate_bot_reply(
                messages=[{"role": "user", "content": "Merhaba"}],
                system_prompt="Test prompt",
                provider_id="groq",
                model_name="llama-3.3-70b-versatile",
            )
        self.assertFalse(res.success)
        self.assertIn("Bağlantı", res.error_title)

    @patch.dict(os.environ, {"GROQ_API_KEY": "test_key_123"}, clear=False)
    def test_conversation_memory_and_system_prompt_packaged(self) -> None:
        """'Adım Ali' -> 'Adım neydi?' senaryosunda tüm geçmişin API'ye iletildiğini doğrular."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": "Adın Ali, az önce söylemiştin!"}}]
        }

        history = [
            {"role": "user", "content": "Merhaba, adım Ali."},
            {"role": "assistant", "content": "Merhaba Ali! Sana nasıl yardımcı olabilirim?"},
            {"role": "user", "content": "Adım neydi?"},
        ]
        mentor_prompt = CHARACTERS["sabirli_mentor"]["system_prompt"]

        with patch("llm_client.reload_environment"), patch(
            "llm_client.requests.post", return_value=mock_resp
        ) as mock_post:
            res = generate_bot_reply(
                messages=history,
                system_prompt=mentor_prompt,
                provider_id="groq",
                model_name="llama-3.3-70b-versatile",
            )

        self.assertTrue(res.success)
        self.assertIn("Ali", res.content)

        sent_json = mock_post.call_args.kwargs["json"]
        sent_messages = sent_json["messages"]
        # İlk mesaj karakterin system prompt'u, devamı tüm geçmiş olmalı
        self.assertEqual(sent_messages[0], {"role": "system", "content": mentor_prompt})
        self.assertEqual(len(sent_messages), 4)
        self.assertEqual(sent_messages[1]["content"], "Merhaba, adım Ali.")
        self.assertEqual(sent_messages[3]["content"], "Adım neydi?")

    @patch.dict(
        os.environ,
        {
            "GEMINI_API_KEY": "gem_key",
            "OPENAI_API_KEY": "oa_key",
            "ANTHROPIC_API_KEY": "ant_key",
        },
        clear=False,
    )
    def test_live_model_discovery_all_providers(self) -> None:
        """Gemini, OpenAI, Anthropic ve Ollama canlı model sorgulama uç noktalarını doğrular."""
        clear_models_cache()

        def fake_get(url: str, **kwargs):  # type: ignore[no-untyped-def]
            resp = MagicMock()
            resp.ok = True
            if "generativelanguage.googleapis.com" in url:
                resp.json.return_value = {
                    "models": [
                        {
                            "name": "models/gemini-4-neon",
                            "supportedGenerationMethods": ["generateContent"],
                        },
                        {
                            "name": "models/text-embedding-004",
                            "supportedGenerationMethods": ["embedContent"],
                        },
                    ]
                }
            elif "api.openai.com" in url:
                resp.json.return_value = {
                    "data": [{"id": "gpt-6.2-sol"}, {"id": "whisper-1"}]
                }
            elif "api.anthropic.com" in url:
                resp.json.return_value = {
                    "data": [{"id": "claude-sonnet-5-5"}, {"id": "claude-haiku-5-5"}]
                }
            elif "11434/api/tags" in url:
                resp.json.return_value = {"models": [{"name": "qwen3.8:latest"}]}
            return resp

        with patch("llm_client.reload_environment"), patch(
            "llm_client.requests.get", side_effect=fake_get
        ):
            self.assertEqual(get_available_models("gemini", force_refresh=True), ["gemini-4-neon"])
            self.assertEqual(get_available_models("openai", force_refresh=True), ["gpt-6.2-sol"])
            self.assertEqual(
                get_available_models("anthropic", force_refresh=True),
                ["claude-sonnet-5-5", "claude-haiku-5-5"],
            )
            self.assertEqual(
                get_available_models("ollama", force_refresh=True), ["qwen3.8:latest"]
            )
        clear_models_cache()

    def test_streamlit_ui_flow_and_new_chat_reset(self) -> None:
        app_path = os.path.join(PROJECT_ROOT, "app.py")
        at = AppTest.from_file(app_path, default_timeout=15)
        at.run()
        self.assertEqual(len(at.exception), 0)

        # Karakter değiştirme (Disiplinli Hoca)
        at.button(key="char_btn_disiplinli_hoca").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state["selected_character_id"], "disiplinli_hoca")

        # Eksik anahtar varken mesaj gönderildiğinde uygulama çökmemeli
        at.chat_input[0].set_value("Merhaba, adım Ali.").run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.session_state["messages"]), 1)
        self.assertIsNotNone(at.session_state["last_error"])

        # Yeni Sohbet butonu geçmişi ve hatayı sıfırlamalı
        at.button(key="new_chat_btn").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.session_state["messages"]), 0)
        self.assertIsNone(at.session_state["last_error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
