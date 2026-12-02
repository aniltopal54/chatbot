"""
Yapay Zeka API İstemcisi (Multi-Provider LLM Katmanı)

Bu modül:
1. .env dosyasından API anahtarlarını güvenli şekilde okur (kod içinde gizli bilgi tutulmaz).
2. Şimdiye kadarki TÜM konuşma geçmişini (messages) ve seçili karakterin talimatını
   (system prompt) tek bir pakette birleştirerek modele gönderir (hafıza mekanizması).
3. İnternet kesintisi, eksik/hatalı API anahtarı veya kota aşımı gibi durumlarda
   uygulamanın çökmesini önler ve kullanıcıya anlaşılır Türkçe hata mesajları döndürür.
"""

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ENV_PATH = os.path.join(PROJECT_DIR, ".env")


@dataclass
class LLMResponse:
    """API çağrısının sonucunu güvenli bir yapıda taşır."""

    success: bool
    content: str = ""
    error_title: str = ""
    error_message: str = ""
    provider_used: str = ""
    model_used: str = ""


PROVIDERS: Dict[str, Dict[str, object]] = {
    "gemini": {
        "label": "Google Gemini",
        "env_key": "GEMINI_API_KEY",
        "models": ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-pro"],
        "key_url": "https://aistudio.google.com/apikey",
        "requires_key": True,
    },
    "groq": {
        "label": "Groq (Ultra Hızlı)",
        "env_key": "GROQ_API_KEY",
        "models": ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
        "key_url": "https://console.groq.com/keys",
        "requires_key": True,
    },
    "openai": {
        "label": "OpenAI (ChatGPT)",
        "env_key": "OPENAI_API_KEY",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"],
        "key_url": "https://platform.openai.com/api-keys",
        "requires_key": True,
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "env_key": "ANTHROPIC_API_KEY",
        "models": ["claude-3-5-haiku-latest", "claude-sonnet-4-20250514"],
        "key_url": "https://console.anthropic.com/",
        "requires_key": True,
    },
    "ollama": {
        "label": "Ollama (Yerel / Ücretsiz)",
        "env_key": "OLLAMA_BASE_URL",
        "models": ["llama3.2", "qwen2.5", "mistral", "gemma2"],
        "key_url": "https://ollama.com/",
        "requires_key": False,
    },
}


def reload_environment() -> None:
    """Proje klasöründeki .env dosyasından ortam değişkenlerini otomatik yükler."""
    load_dotenv(dotenv_path=DEFAULT_ENV_PATH, override=True)


def get_masked_key_preview(provider_id: str) -> str:
    """Kayıtlı API anahtarının güvenli maskelenmiş önizlemesini döndürür (ör. AIza...9x2Q)."""
    reload_environment()
    info = PROVIDERS.get(provider_id, {})
    env_name = str(info.get("env_key", ""))
    val = os.getenv(env_name, "").strip()
    if not val:
        return ""
    if len(val) <= 8:
        return "••••••••"
    return f"{val[:4]}••••••••{val[-4:]}"


def detect_configured_provider() -> Tuple[str, bool]:
    """
    .env dosyasını kontrol ederek anahtarı tanımlanmış ilk sağlayıcıyı bulur.
    Hiçbir anahtar tanımlı değilse varsayılan olarak ('gemini', False) döndürür.
    """
    reload_environment()
    for provider_id in ["gemini", "groq", "openai", "anthropic"]:
        env_name = str(PROVIDERS[provider_id]["env_key"])
        val = os.getenv(env_name, "").strip()
        if val:
            return provider_id, True
    return "gemini", False


def has_valid_configuration(provider_id: str) -> bool:
    """Seçili sağlayıcı için gerekli API anahtarının mevcut olup olmadığını kontrol eder."""
    reload_environment()
    info = PROVIDERS.get(provider_id, {})
    if not info.get("requires_key", True):
        return True
    env_name = str(info.get("env_key", ""))
    return bool(os.getenv(env_name, "").strip())


_GROQ_MODELS_CACHE: List[str] = []


def get_available_models(provider_id: str) -> List[str]:
    """
    Sağlayıcının güncel sohbet modellerini döndürür.
    Groq seçiliyse API'den canlı aktif modelleri sorgular (kullanımdan kalkan modelleri önler).
    """
    default_list = [str(m) for m in PROVIDERS[provider_id]["models"]]  # type: ignore[index]
    if provider_id != "groq":
        return default_list

    if _GROQ_MODELS_CACHE:
        return list(_GROQ_MODELS_CACHE)

    reload_environment()
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return default_list

    try:
        resp = requests.get(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5,
        )
        if resp.ok:
            excluded = ("whisper", "orpheus", "guard", "safeguard", "tts", "embed")
            live_ids = [
                str(item["id"])
                for item in resp.json().get("data", [])
                if item.get("id") and not any(ex in str(item["id"]).lower() for ex in excluded)
            ]
            if live_ids:
                # Tercih edilen güçlü modelleri listenin en başına al
                preferred = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
                ordered = [m for m in preferred if m in live_ids] + [
                    m for m in sorted(live_ids) if m not in preferred
                ]
                _GROQ_MODELS_CACHE.extend(ordered)
                return list(_GROQ_MODELS_CACHE)
    except Exception:
        pass

    return default_list


def _clean_model_output(text: str) -> str:
    """Bazı düşünme (reasoning) modellerinin ürettiği <think>...</think> bloklarını temizler."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    return cleaned or text.strip()


def save_api_key_to_env(
    env_key_name: str, api_key_value: str, env_path: str = DEFAULT_ENV_PATH
) -> None:
    """
    Kullanıcının girdiği API anahtarını güvenli biçimde yerel .env dosyasına yazar.
    (.env dosyası .gitignore içinde olduğu için GitHub'a gitmez.)
    """
    cleaned = api_key_value.strip()
    lines: List[str] = []
    found = False

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

    new_lines: List[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(f"{env_key_name}="):
            new_lines.append(f"{env_key_name}={cleaned}\n")
            found = True
        else:
            new_lines.append(line)

    if not found:
        if new_lines and not new_lines[-1].endswith("\n"):
            new_lines.append("\n")
        new_lines.append(f"{env_key_name}={cleaned}\n")

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    reload_environment()


def _clean_history(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Konuşma geçmişindeki geçerli user/assistant mesajlarını sırasıyla hazırlar."""
    cleaned: List[Dict[str, str]] = []
    for msg in messages:
        role = msg.get("role", "")
        content = str(msg.get("content", "")).strip()
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content})
    return cleaned


def generate_bot_reply(
    messages: List[Dict[str, str]],
    system_prompt: str,
    provider_id: str,
    model_name: str,
    timeout_seconds: int = 45,
) -> LLMResponse:
    """
    Şimdiye kadarki tüm konuşmayı (messages) + seçili karakterin talimatını (system_prompt)
    paketleyip seçili yapay zeka API'sine gönderir ve cevabı döndürür.
    """
    reload_environment()
    provider_info = PROVIDERS.get(provider_id)
    if not provider_info:
        return LLMResponse(
            success=False,
            error_title="Geçersiz Model Sağlayıcısı",
            error_message=f"'{provider_id}' adında bir sağlayıcı tanımlı değil.",
        )

    provider_label = str(provider_info["label"])
    env_key_name = str(provider_info["env_key"])
    requires_key = bool(provider_info["requires_key"])
    api_key = os.getenv(env_key_name, "").strip()

    if requires_key and not api_key:
        return LLMResponse(
            success=False,
            error_title=f"{provider_label} API Anahtarı Bulunamadı",
            error_message=(
                f"Proje klasöründeki `.env` dosyasında `{env_key_name}` tanımlı değil veya boş. "
                f"Lütfen `.env` dosyasına geçerli API anahtarınızı ekleyin ya da sol paneldeki "
                f"**Model & API Ayarları** bölümünden anahtarınızı kaydedin."
            ),
            provider_used=provider_label,
            model_used=model_name,
        )

    history = _clean_history(messages)
    if not history:
        return LLMResponse(
            success=False,
            error_title="Boş Mesaj",
            error_message="Gönderilecek bir mesaj bulunamadı. Lütfen bir mesaj yazıp tekrar deneyin.",
        )

    try:
        if provider_id == "gemini":
            reply_text = _call_gemini(api_key, model_name, system_prompt, history, timeout_seconds)
        elif provider_id == "groq":
            reply_text = _call_openai_compatible(
                url="https://api.groq.com/openai/v1/chat/completions",
                api_key=api_key,
                model=model_name,
                system_prompt=system_prompt,
                history=history,
                timeout=timeout_seconds,
            )
        elif provider_id == "openai":
            reply_text = _call_openai_compatible(
                url="https://api.openai.com/v1/chat/completions",
                api_key=api_key,
                model=model_name,
                system_prompt=system_prompt,
                history=history,
                timeout=timeout_seconds,
            )
        elif provider_id == "anthropic":
            reply_text = _call_anthropic(api_key, model_name, system_prompt, history, timeout_seconds)
        elif provider_id == "ollama":
            base_url = api_key or "http://localhost:11434"
            reply_text = _call_ollama(base_url, model_name, system_prompt, history, timeout_seconds)
        else:
            raise ValueError("Desteklenmeyen sağlayıcı.")

        return LLMResponse(
            success=True,
            content=reply_text,
            provider_used=provider_label,
            model_used=model_name,
        )

    except requests.exceptions.ConnectionError:
        if provider_id == "ollama":
            msg = (
                "Yerel Ollama sunucusuna bağlanılamadı (`http://localhost:11434`). "
                "Bilgisayarınızda Ollama uygulamasının açık olduğundan ve seçili modelin "
                f"(`ollama pull {model_name}`) indirildiğinden emin olun."
            )
        else:
            msg = (
                "İnternet bağlantısı kurulamadı veya API sunucusuna erişilemiyor. "
                "Lütfen internet bağlantınızı kontrol edip tekrar deneyin."
            )
        return LLMResponse(
            success=False,
            error_title="Bağlantı Hatası",
            error_message=msg,
            provider_used=provider_label,
            model_used=model_name,
        )

    except requests.exceptions.Timeout:
        return LLMResponse(
            success=False,
            error_title="Zaman Aşımı (Timeout)",
            error_message=(
                f"{provider_label} sunucusu {timeout_seconds} saniye içinde yanıt vermedi. "
                "Yoğunluk olabilir; lütfen birkaç saniye sonra tekrar deneyin."
            ),
            provider_used=provider_label,
            model_used=model_name,
        )

    except PermissionError as exc:
        return LLMResponse(
            success=False,
            error_title="API Anahtarı Geçersiz veya Yetkisiz",
            error_message=str(exc),
            provider_used=provider_label,
            model_used=model_name,
        )

    except RuntimeError as exc:
        return LLMResponse(
            success=False,
            error_title=f"{provider_label} Servis Uyarısı",
            error_message=str(exc),
            provider_used=provider_label,
            model_used=model_name,
        )

    except Exception as exc:
        return LLMResponse(
            success=False,
            error_title="Beklenmeyen Bir Sorun Oluştu",
            error_message=(
                f"İstek işlenirken beklenmeyen bir hata meydana geldi: {exc}. "
                "Lütfen ayarlarınızı kontrol edip tekrar deneyin."
            ),
            provider_used=provider_label,
            model_used=model_name,
        )


def _call_gemini(
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> str:
    """Google Gemini REST API çağrısı (tüm konuşma geçmişi + system_instruction ile)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    contents = []
    for msg in history:
        gemini_role = "user" if msg["role"] == "user" else "model"
        contents.append({"role": gemini_role, "parts": [{"text": msg["content"]}]})

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7},
    }

    resp = requests.post(
        url,
        params={"key": api_key},
        headers={"Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    _check_http_errors(resp, "GEMINI_API_KEY")
    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise RuntimeError("Model bu mesaja uygun bir yanıt üretemedi (güvenlik filtresi veya boş yanıt).")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise RuntimeError("Modelden boş bir yanıt döndü.")
    return text


def _call_openai_compatible(
    url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> str:
    """OpenAI ve Groq uyumlu Chat Completions çağrısı (system prompt + tüm geçmiş)."""
    packaged_messages = [{"role": "system", "content": system_prompt}] + history
    payload = {
        "model": model,
        "messages": packaged_messages,
        "temperature": 0.7,
    }
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=timeout,
    )
    # Eski oturumda kullanımdan kaldırılmış bir Groq modeli seçili kaldıysa güncel modelle otomatik kurtar
    if resp.status_code == 400 and "groq.com" in url and "decommissioned" in resp.text.lower():
        fallback_models = get_available_models("groq")
        fallback_model = fallback_models[0] if fallback_models else "openai/gpt-oss-120b"
        if fallback_model != model:
            payload["model"] = fallback_model
            resp = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=timeout,
            )

    env_hint = "GROQ_API_KEY" if "groq.com" in url else "OPENAI_API_KEY"
    _check_http_errors(resp, env_hint)
    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError("API yanıtında geçerli bir mesaj seçeneği bulunamadı.")
    raw_content = str(choices[0].get("message", {}).get("content", ""))
    return _clean_model_output(raw_content)


def _call_anthropic(
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> str:
    """Anthropic Claude Messages API çağrısı (system + tüm konuşma geçmişi)."""
    payload = {
        "model": model,
        "max_tokens": 1024,
        "system": system_prompt,
        "messages": history,
    }
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=timeout,
    )
    _check_http_errors(resp, "ANTHROPIC_API_KEY")
    data = resp.json()
    blocks = data.get("content", [])
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
    if not text:
        raise RuntimeError("Claude modelinden boş yanıt döndü.")
    return text


def _call_ollama(
    base_url: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> str:
    """Yerel Ollama /api/chat çağrısı (system prompt + tüm konuşma geçmişi)."""
    endpoint = f"{base_url.rstrip('/')}/api/chat"
    packaged_messages = [{"role": "system", "content": system_prompt}] + history
    payload = {
        "model": model,
        "messages": packaged_messages,
        "stream": False,
    }
    resp = requests.post(endpoint, json=payload, timeout=timeout)
    if resp.status_code == 404:
        raise RuntimeError(
            f"Ollama üzerinde `{model}` modeli bulunamadı. Terminalde `ollama pull {model}` komutunu çalıştırın."
        )
    _check_http_errors(resp, "OLLAMA_BASE_URL")
    data = resp.json()
    return str(data.get("message", {}).get("content", "")).strip()


def _check_http_errors(resp: requests.Response, env_key_hint: str) -> None:
    """HTTP hata kodlarını kullanıcı dostu Türkçe açıklamalara dönüştürür."""
    if resp.status_code < 400:
        return

    detail = ""
    try:
        err_json = resp.json()
        if isinstance(err_json, dict):
            err_obj = err_json.get("error", err_json)
            if isinstance(err_obj, dict):
                detail = str(err_obj.get("message", ""))
            elif isinstance(err_obj, str):
                detail = err_obj
    except Exception:
        detail = resp.text[:200]

    if resp.status_code in (400, 401, 403):
        if "API_KEY_INVALID" in resp.text or resp.status_code in (401, 403):
            raise PermissionError(
                f"Girilen `{env_key_hint}` anahtarı geçersiz veya yetkisiz görünüyor. "
                f"Lütfen `.env` dosyasındaki anahtarınızı kontrol edin. "
                f"{f'(Detay: {detail})' if detail else ''}"
            )
        raise RuntimeError(
            f"API isteği reddedildi (Kod {resp.status_code}). "
            f"{f'Detay: {detail}' if detail else 'Model adını veya API anahtarınızı kontrol edin.'}"
        )

    if resp.status_code == 429:
        raise RuntimeError(
            "API kullanım kotası veya hız limiti (Rate Limit - 429) aşıldı. "
            "Lütfen birkaç saniye bekleyip tekrar deneyin veya farklı bir model/sağlayıcı seçin."
        )

    if resp.status_code >= 500:
        raise RuntimeError(
            f"Yapay zeka sağlayıcısının sunucularında geçici bir sorun var (Kod {resp.status_code}). "
            "Lütfen birazdan tekrar deneyin."
        )

    raise RuntimeError(f"API Hatası (Kod {resp.status_code}): {detail or 'Bilinmeyen hata.'}")
