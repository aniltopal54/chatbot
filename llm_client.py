"""
Yapay Zeka API İstemcisi (Multi-Provider LLM Katmanı)

Bu modül:
1. .env dosyasından API anahtarlarını güvenli şekilde okur (kod içinde gizli bilgi tutulmaz).
2. Beş sağlayıcının tamamı (Google Gemini, Groq, OpenAI, Anthropic Claude ve yerel Ollama)
   için güncel modelleri doğrudan resmi /models API uç noktalarından canlı olarak çeker.
3. Şimdiye kadarki TÜM konuşma geçmişini (messages) ve seçili karakterin talimatını
   (system prompt) tek bir pakette birleştirerek modele gönderir (hafıza mekanizması).
4. Kullanımdan kaldırılan (deprecated/decommissioned) bir model seçili kalırsa tüm
   sağlayıcılarda otomatik olarak en güncel aktif modele geçiş yapar.
5. İnternet kesintisi, eksik/hatalı API anahtarı veya kota aşımı gibi durumlarda
   uygulamanın çökmesini önler ve kullanıcıya anlaşılır Türkçe hata mesajları döndürür.
"""

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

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


# Anahtar girilmeden önce gösterilecek en güncel 2026 model listeleri
# (API anahtarı mevcut olduğunda resmi sunucudan canlı liste çekilerek güncellenir)
PROVIDERS: Dict[str, Dict[str, object]] = {
    "gemini": {
        "label": "Google Gemini",
        "env_key": "GEMINI_API_KEY",
        "models": [
            "gemini-3-flash-preview",
            "gemini-flash-lite-latest",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
            "gemini-flash-latest",
        ],
        "key_url": "https://aistudio.google.com/apikey",
        "requires_key": True,
    },
    "groq": {
        "label": "Groq (Ultra Hızlı)",
        "env_key": "GROQ_API_KEY",
        "models": [
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
            "allam-2-7b",
        ],
        "key_url": "https://console.groq.com/keys",
        "requires_key": True,
    },
    "openai": {
        "label": "OpenAI (ChatGPT)",
        "env_key": "OPENAI_API_KEY",
        "models": [
            "gpt-6.2-sol",
            "gpt-6-luna",
            "gpt-6.1-terra",
            "gpt-6.2-astra",
            "gpt-4o-mini",
        ],
        "key_url": "https://platform.openai.com/api-keys",
        "requires_key": True,
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "env_key": "ANTHROPIC_API_KEY",
        "models": [
            "claude-sonnet-5-5",
            "claude-haiku-5-5",
            "claude-opus-5-5",
            "claude-fable-5-2",
        ],
        "key_url": "https://console.anthropic.com/",
        "requires_key": True,
    },
    "ollama": {
        "label": "Ollama (Yerel / Ücretsiz)",
        "env_key": "OLLAMA_BASE_URL",
        "models": [
            "qwen3.8",
            "llama4",
            "gemma3",
            "deepseek-r1",
            "llama3.2",
        ],
        "key_url": "https://ollama.com/",
        "requires_key": False,
    },
}

_LIVE_MODELS_CACHE: Dict[str, List[str]] = {}


def reload_environment() -> None:
    """Proje klasöründeki .env dosyasından ortam değişkenlerini otomatik yükler."""
    load_dotenv(dotenv_path=DEFAULT_ENV_PATH, override=True)


def clear_models_cache(provider_id: str = "") -> None:
    """Canlı model önbelleğini temizler (yeni anahtar kaydedildiğinde veya yenile butonunda)."""
    if provider_id:
        _LIVE_MODELS_CACHE.pop(provider_id, None)
    else:
        _LIVE_MODELS_CACHE.clear()


def get_masked_key_preview(provider_id: str) -> str:
    """Kayıtlı API anahtarının güvenli maskelenmiş önizlemesini döndürür (ör. AIza••••••••9x2Q)."""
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
    .env dosyasını kontrol ederek son seçilen (DEFAULT_PROVIDER) veya anahtarı
    tanımlanmış ilk sağlayıcıyı otomatik olarak bulur.
    """
    reload_environment()
    preferred = os.getenv("DEFAULT_PROVIDER", "").strip()
    if preferred in PROVIDERS and has_valid_configuration(preferred):
        return preferred, True

    for provider_id in ["gemini", "groq", "openai", "anthropic"]:
        env_name = str(PROVIDERS[provider_id]["env_key"])
        val = os.getenv(env_name, "").strip()
        if val:
            return provider_id, True
    return "gemini", False


def get_saved_default_model(provider_id: str) -> str:
    """Son seçilen modeli (.env içindeki DEFAULT_MODEL) geçerliyse döndürür."""
    reload_environment()
    saved_provider = os.getenv("DEFAULT_PROVIDER", "").strip()
    saved_model = os.getenv("DEFAULT_MODEL", "").strip()
    models = get_available_models(provider_id)
    if saved_provider == provider_id and saved_model in models:
        return saved_model
    return str(models[0])


def has_valid_configuration(provider_id: str) -> bool:
    """Seçili sağlayıcı için gerekli API anahtarının mevcut olup olmadığını kontrol eder."""
    reload_environment()
    info = PROVIDERS.get(provider_id, {})
    if not info.get("requires_key", True):
        return True
    env_name = str(info.get("env_key", ""))
    return bool(os.getenv(env_name, "").strip())


def _prioritize_models(live_ids: List[str], preferred: List[str]) -> List[str]:
    """Tercih edilen güncel modelleri listenin en başına yerleştirir, kalanları korur."""
    unique_live = list(dict.fromkeys(live_ids))
    top: List[str] = []
    for pref in preferred:
        for m in unique_live:
            if m == pref and m not in top:
                top.append(m)
        for m in unique_live:
            if m.startswith(pref) and m not in top:
                top.append(m)
    rest = [m for m in unique_live if m not in top]
    return top + rest


def get_available_models(provider_id: str, force_refresh: bool = False) -> List[str]:
    """
    Tüm sağlayıcılar (Gemini, Groq, OpenAI, Claude, Ollama) için aktif sohbet modellerini
    canlı olarak resmi API uç noktalarından çeker; anahtar yoksa güncel varsayılanları döndürür.
    """
    default_list = [str(m) for m in PROVIDERS[provider_id]["models"]]  # type: ignore[index]

    if not force_refresh and provider_id in _LIVE_MODELS_CACHE:
        return list(_LIVE_MODELS_CACHE[provider_id])

    reload_environment()
    env_name = str(PROVIDERS[provider_id]["env_key"])
    api_key = os.getenv(env_name, "").strip()

    live_models: List[str] = []
    try:
        if provider_id == "gemini" and api_key:
            live_models = _fetch_gemini_models(api_key)
        elif provider_id == "groq" and api_key:
            live_models = _fetch_groq_models(api_key)
        elif provider_id == "openai" and api_key:
            live_models = _fetch_openai_models(api_key)
        elif provider_id == "anthropic" and api_key:
            live_models = _fetch_anthropic_models(api_key)
        elif provider_id == "ollama":
            live_models = _fetch_ollama_models(api_key or "http://localhost:11434")
    except Exception:
        live_models = []

    if live_models:
        _LIVE_MODELS_CACHE[provider_id] = live_models
        return list(live_models)

    return default_list


def is_using_live_models(provider_id: str) -> bool:
    """Seçili sağlayıcı için sunucudan canlı model listesi çekilip çekilmediğini döndürür."""
    return provider_id in _LIVE_MODELS_CACHE and len(_LIVE_MODELS_CACHE[provider_id]) > 0


def _fetch_gemini_models(api_key: str) -> List[str]:
    """Google Gemini /v1beta/models uç noktasından ücretsiz kotaya uygun metin modellerini çeker."""
    resp = requests.get(
        "https://generativelanguage.googleapis.com/v1beta/models",
        params={"key": api_key, "pageSize": 100},
        timeout=5,
    )
    if not resp.ok:
        return []
    excluded = (
        "embedding",
        "imagen",
        "image",
        "veo",
        "tts",
        "audio",
        "live",
        "aqa",
        "learnlm",
        "bisheng",
        "vision-latest",
        "customtools",
        "robotics",
        "computer-use",
    )
    models: List[str] = []
    for item in resp.json().get("models", []):
        methods = item.get("supportedGenerationMethods", [])
        raw_name = str(item.get("name", ""))
        short_id = raw_name.replace("models/", "")
        if (
            "generateContent" in methods
            and short_id.startswith("gemini")
            and not any(ex in short_id.lower() for ex in excluded)
        ):
            models.append(short_id)

    # Ücretsiz planda (Free Tier) kotası yüksek ve hızlı Flash / Flash-Lite modellerini en başa koy
    preferred = [
        "gemini-3-flash-preview",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash",
        "gemini-flash-latest",
    ]
    return _prioritize_models(sorted(models, reverse=True), preferred)


def _fetch_groq_models(api_key: str) -> List[str]:
    """Groq /openai/v1/models uç noktasından aktif sohbet modellerini çeker."""
    resp = requests.get(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=5,
    )
    if not resp.ok:
        return []
    excluded = ("whisper", "orpheus", "guard", "safeguard", "tts", "embed", "playai")
    live_ids = [
        str(item["id"])
        for item in resp.json().get("data", [])
        if item.get("id") and not any(ex in str(item["id"]).lower() for ex in excluded)
    ]
    preferred = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b", "llama", "qwen"]
    return _prioritize_models(sorted(live_ids), preferred)


def _fetch_openai_models(api_key: str) -> List[str]:
    """OpenAI /v1/models uç noktasından aktif GPT sohbet modellerini çeker."""
    resp = requests.get(
        "https://api.openai.com/v1/models",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=5,
    )
    if not resp.ok:
        return []
    excluded = (
        "whisper",
        "tts",
        "dall-e",
        "image",
        "embedding",
        "moderation",
        "realtime",
        "audio",
        "transcribe",
        "babbage",
        "davinci",
        "instruct",
        "search",
        "codex",
    )
    live_ids = [
        str(item["id"])
        for item in resp.json().get("data", [])
        if item.get("id")
        and str(item["id"]).startswith(("gpt-", "chatgpt-"))
        and not any(ex in str(item["id"]).lower() for ex in excluded)
    ]
    preferred = [
        "gpt-6.2-sol",
        "gpt-6-luna",
        "gpt-6.1-terra",
        "gpt-6.2-astra",
        "gpt-6",
        "gpt-5",
        "gpt-4.1",
        "gpt-4o",
    ]
    return _prioritize_models(sorted(live_ids, reverse=True), preferred)


def _fetch_anthropic_models(api_key: str) -> List[str]:
    """Anthropic /v1/models uç noktasından güncel Claude modellerini çeker."""
    resp = requests.get(
        "https://api.anthropic.com/v1/models",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        timeout=5,
    )
    if not resp.ok:
        return []
    live_ids = [
        str(item["id"])
        for item in resp.json().get("data", [])
        if item.get("id") and str(item["id"]).startswith("claude")
    ]
    preferred = [
        "claude-sonnet-5-5",
        "claude-haiku-5-5",
        "claude-opus-5-5",
        "claude-fable-5-2",
        "claude-sonnet",
        "claude-haiku",
        "claude-opus",
    ]
    return _prioritize_models(live_ids, preferred)


def _fetch_ollama_models(base_url: str) -> List[str]:
    """Bilgisayarda çalışan yerel Ollama sunucusundan (/api/tags) yüklü modelleri çeker."""
    resp = requests.get(f"{base_url.rstrip('/')}/api/tags", timeout=2)
    if not resp.ok:
        return []
    return [
        str(item["name"])
        for item in resp.json().get("models", [])
        if item.get("name")
    ]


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
    clear_models_cache()


def _clean_history(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Konuşma geçmişindeki geçerli user/assistant mesajlarını sırasıyla hazırlar."""
    cleaned: List[Dict[str, str]] = []
    for msg in messages:
        role = msg.get("role", "")
        content = str(msg.get("content", "")).strip()
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content})
    return cleaned


def _get_other_configured_providers(exclude_provider: str) -> List[str]:
    """Kota aşımı (429) durumunda devreye girebilecek diğer kayıtlı sağlayıcıları bulur."""
    backups: List[str] = []
    for pid in ["groq", "gemini", "openai", "anthropic"]:
        if pid != exclude_provider and has_valid_configuration(pid):
            backups.append(pid)
    return backups


def generate_bot_reply(
    messages: List[Dict[str, str]],
    system_prompt: str,
    provider_id: str,
    model_name: str,
    timeout_seconds: int = 25,
    allow_provider_failover: bool = True,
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
        actual_model = model_name
        if provider_id == "gemini":
            reply_text, actual_model = _call_gemini(
                api_key, model_name, system_prompt, history, timeout_seconds
            )
        elif provider_id == "groq":
            reply_text, actual_model = _call_openai_compatible(
                provider_id="groq",
                url="https://api.groq.com/openai/v1/chat/completions",
                api_key=api_key,
                model=model_name,
                system_prompt=system_prompt,
                history=history,
                timeout=timeout_seconds,
            )
        elif provider_id == "openai":
            reply_text, actual_model = _call_openai_compatible(
                provider_id="openai",
                url="https://api.openai.com/v1/chat/completions",
                api_key=api_key,
                model=model_name,
                system_prompt=system_prompt,
                history=history,
                timeout=timeout_seconds,
            )
        elif provider_id == "anthropic":
            reply_text, actual_model = _call_anthropic(
                api_key, model_name, system_prompt, history, timeout_seconds
            )
        elif provider_id == "ollama":
            base_url = api_key or "http://localhost:11434"
            reply_text, actual_model = _call_ollama(
                base_url, model_name, system_prompt, history, timeout_seconds
            )
        else:
            raise ValueError("Desteklenmeyen sağlayıcı.")

        return LLMResponse(
            success=True,
            content=reply_text,
            provider_used=provider_label,
            model_used=actual_model,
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
        err_str = str(exc)
        # Seçili sağlayıcının tüm modellerinde kota/yoğunluk (429 / 503) varsa .env'deki yedek servise geç
        if allow_provider_failover and ("429" in err_str or "503" in err_str or "kota" in err_str.lower()):
            for backup_pid in _get_other_configured_providers(provider_id):
                backup_models = get_available_models(backup_pid)
                if backup_models:
                    backup_res = generate_bot_reply(
                        messages=messages,
                        system_prompt=system_prompt,
                        provider_id=backup_pid,
                        model_name=backup_models[0],
                        timeout_seconds=timeout_seconds,
                        allow_provider_failover=False,
                    )
                    if backup_res.success:
                        return backup_res

        return LLMResponse(
            success=False,
            error_title=f"{provider_label} Servis Uyarısı",
            error_message=err_str,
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


def _should_failover_model(resp: requests.Response) -> bool:
    """
    Model kullanımdan kalktıysa (404/400), ücretsiz planda kotası 0 ise (429)
    veya o model sunucusu anlık yoğunsa (503) yedek modele geçiş yapılmasını sağlar.
    """
    if resp.status_code in (404, 429, 503):
        return True
    if resp.status_code == 400:
        lower = resp.text.lower()
        keywords = (
            "decommissioned",
            "model_not_found",
            "not_found",
            "is not found",
            "does not exist",
            "deprecated",
            "no longer supported",
            "response modalities",
        )
        return any(k in lower for k in keywords)
    return False


def _candidate_fallback_models(provider_id: str, current_model: str, limit: int = 3) -> List[str]:
    """Seçili model başarısız olduğunda denenecek alternatif aktif modelleri döndürür."""
    live = get_available_models(provider_id)
    if not live:
        live = get_available_models(provider_id, force_refresh=True)
    candidates = [m for m in live if m != current_model]
    return candidates[:limit]


def _call_gemini(
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> Tuple[str, str]:
    """Google Gemini REST API çağrısı (429 kota / 503 yoğunluk / 404 model kurtarma destekli)."""
    contents = [
        {"role": "user" if msg["role"] == "user" else "model", "parts": [{"text": msg["content"]}]}
        for msg in history
    ]
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7},
    }

    used_model = model
    resp = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{used_model}:generateContent",
        params={"key": api_key},
        headers={"Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )

    if _should_failover_model(resp):
        for candidate in _candidate_fallback_models("gemini", used_model, limit=3):
            try:
                retry_resp = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{candidate}:generateContent",
                    params={"key": api_key},
                    headers={"Content-Type": "application/json"},
                    json=payload,
                    timeout=timeout,
                )
                resp = retry_resp
                used_model = candidate
                if not _should_failover_model(resp):
                    break
            except requests.exceptions.Timeout:
                continue

    _check_http_errors(resp, "GEMINI_API_KEY")
    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise RuntimeError("Model bu mesaja uygun bir yanıt üretemedi (güvenlik filtresi veya boş yanıt).")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought", False)).strip()
    if not text:
        text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise RuntimeError("Modelden boş bir yanıt döndü.")
    return _clean_model_output(text), used_model


def _call_openai_compatible(
    provider_id: str,
    url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> Tuple[str, str]:
    """OpenAI ve Groq uyumlu Chat Completions çağrısı (429 kota ve model kurtarma destekli)."""
    packaged_messages = [{"role": "system", "content": system_prompt}] + history
    used_model = model
    payload: Dict[str, object] = {
        "model": used_model,
        "messages": packaged_messages,
        "temperature": 0.7,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=timeout)

    if _should_failover_model(resp):
        for candidate in _candidate_fallback_models(provider_id, used_model, limit=3):
            used_model = candidate
            payload["model"] = used_model
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
            if not _should_failover_model(resp):
                break

    # Yeni nesil OpenAI reasoning modelleri özel temperature değerini reddederse parametresiz dene
    if resp.status_code == 400 and "temperature" in resp.text.lower():
        payload.pop("temperature", None)
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)

    env_hint = "GROQ_API_KEY" if provider_id == "groq" else "OPENAI_API_KEY"
    _check_http_errors(resp, env_hint)
    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError("API yanıtında geçerli bir mesaj seçeneği bulunamadı.")
    raw_content = str(choices[0].get("message", {}).get("content", ""))
    return _clean_model_output(raw_content), used_model


def _call_anthropic(
    api_key: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> Tuple[str, str]:
    """Anthropic Claude Messages API çağrısı (429 kota ve model kurtarma destekli)."""
    used_model = model
    payload = {
        "model": used_model,
        "max_tokens": 1024,
        "system": system_prompt,
        "messages": history,
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }

    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers=headers,
        json=payload,
        timeout=timeout,
    )

    if _should_failover_model(resp):
        for candidate in _candidate_fallback_models("anthropic", used_model, limit=3):
            used_model = candidate
            payload["model"] = used_model
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            if not _should_failover_model(resp):
                break

    _check_http_errors(resp, "ANTHROPIC_API_KEY")
    data = resp.json()
    blocks = data.get("content", [])
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
    if not text:
        raise RuntimeError("Claude modelinden boş yanıt döndü.")
    return _clean_model_output(text), used_model


def _call_ollama(
    base_url: str,
    model: str,
    system_prompt: str,
    history: List[Dict[str, str]],
    timeout: int,
) -> Tuple[str, str]:
    """Yerel Ollama /api/chat çağrısı (bilgisayarda yüklü modeli otomatik algılar)."""
    endpoint = f"{base_url.rstrip('/')}/api/chat"
    packaged_messages = [{"role": "system", "content": system_prompt}] + history
    used_model = model
    payload = {
        "model": used_model,
        "messages": packaged_messages,
        "stream": False,
    }
    resp = requests.post(endpoint, json=payload, timeout=timeout)

    if resp.status_code == 404:
        installed = get_available_models("ollama", force_refresh=True)
        if is_using_live_models("ollama") and installed and installed[0] != used_model:
            used_model = installed[0]
            payload["model"] = used_model
            resp = requests.post(endpoint, json=payload, timeout=timeout)

    if resp.status_code == 404:
        raise RuntimeError(
            f"Ollama üzerinde `{used_model}` modeli bulunamadı. "
            f"Terminalde `ollama pull {used_model}` komutunu çalıştırın."
        )
    _check_http_errors(resp, "OLLAMA_BASE_URL")
    data = resp.json()
    raw_content = str(data.get("message", {}).get("content", ""))
    return _clean_model_output(raw_content), used_model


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
