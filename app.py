"""
Yapay Zeka Sohbet Botu - Ana Web Uygulaması (Streamlit)

Özellikler:
1. Sohbet Alanı: Ortada, kullanıcı (elektrik yeşili) ve bot (derin indigo) mesajları ayrı balonlarda.
2. Mesaj Kutusu: Altta, Enter tuşu veya "Gönder" butonu ile mesaj gönderimi.
3. Yan Panel: En az 3+ hazır karakter seçimi, özel karakter tasarımı ve "Yeni Sohbet" butonu.
4. Konuşma Hafızası: Her istekte tüm konuşma geçmişi + seçili karakterin system prompt'u modele gönderilir.
5. Bekleme Göstergesi: Cevap üretilirken animasyonlu "yazıyor..." balonu ve spinner.
6. Hata Yönetimi: İnternet veya API anahtarı sorunlarında çökmez; anlaşılır Türkçe uyarı ve tekrar deneme sunar.
"""

from datetime import datetime
import html
import re
import time
from typing import Dict, Any

import streamlit as st

from characters import CHARACTERS
from llm_client import (
    PROVIDERS,
    clear_models_cache,
    detect_configured_provider,
    generate_bot_reply,
    get_available_models,
    get_masked_key_preview,
    get_saved_default_model,
    has_valid_configuration,
    is_using_live_models,
    save_api_key_to_env,
)
from styles import get_custom_css

# ---------------------------------------------------------------------
# 1. SAYFA YAPILANDIRMASI VE ÖZEL TASARIM (CSS)
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Yapay Zeka Sohbet Botu",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(get_custom_css(), unsafe_allow_html=True)


# ---------------------------------------------------------------------
# 2. OTURUM DURUMU (SESSION STATE - HAFIZA YÖNETİMİ)
# ---------------------------------------------------------------------
def init_session_state() -> None:
    """Uygulama ilk açıldığında gerekli session_state değişkenlerini hazırlar."""
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "selected_character_id" not in st.session_state:
        st.session_state.selected_character_id = "sabirli_mentor"

    if "custom_character_name" not in st.session_state:
        st.session_state.custom_character_name = "Özel Asistanım"

    if "custom_system_prompt" not in st.session_state:
        st.session_state.custom_system_prompt = (
            "Sen kullanıcıya Türkçe olarak net, nazik ve yaratıcı yanıtlar veren "
            "kişiselleştirilmiş bir yapay zeka asistanısın. Konuşma geçmişini dikkatle hatırla."
        )

    if "provider_id" not in st.session_state:
        default_provider, _ = detect_configured_provider()
        st.session_state.provider_id = default_provider

    if "model_name" not in st.session_state:
        st.session_state.model_name = get_saved_default_model(st.session_state.provider_id)

    if "last_error" not in st.session_state:
        st.session_state.last_error = None

    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None


init_session_state()


def get_active_character() -> Dict[str, Any]:
    """Seçili hazır karakterin veya özel karakterin bilgilerini döndürür."""
    cid = st.session_state.selected_character_id
    if cid == "custom":
        return {
            "id": "custom",
            "name": st.session_state.custom_character_name.strip() or "Özel Karakter",
            "icon": "✨",
            "role_badge": "Kişisel Tasarım",
            "tagline": "System prompt'u tamamen sizin tarafınızdan tasarlanan özel karakter.",
            "welcome": (
                f"Merhaba! Ben **{html.escape(st.session_state.custom_character_name)}** ✨ "
                "Bana verdiğin özel talimata (system prompt) göre yanıt üretmeye hazırım."
            ),
            "starters": [
                "Merhaba, adım Ali. Kendini kısaca tanıtır mısın?",
                "Bana bugün verimli olmam için 3 öneri ver.",
                "Az önce söylediğim adımı hatırlıyor musun?",
            ],
            "system_prompt": st.session_state.custom_system_prompt,
        }
    return CHARACTERS[cid]


def reset_conversation() -> None:
    """Konuşma geçmişini ve hata durumunu sıfırlar (Yeni Sohbet)."""
    st.session_state.messages = []
    st.session_state.last_error = None
    st.session_state.pending_prompt = None


# ---------------------------------------------------------------------
# 3. YAN PANEL (KARAKTER SEÇİMİ, YENİ SOHBET VE API AYARLARI)
# ---------------------------------------------------------------------
with st.sidebar:
    is_ready = has_valid_configuration(st.session_state.provider_id)
    provider_label = str(PROVIDERS[st.session_state.provider_id]["label"])

    status_html = (
        f'<span class="status-pill status-ready">● {html.escape(provider_label)} Hazır</span>'
        if is_ready
        else '<span class="status-pill status-warn">● API Anahtarı Bekleniyor</span>'
    )

    st.markdown(
        f"""
        <div class="sidebar-brand">
            <div class="sidebar-tag">Proje 1 · LLM Web App</div>
            <div class="sidebar-title">Yapay Zeka Sohbet Botu</div>
            {status_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-label">🎭 Karakter Seçimi</div>', unsafe_allow_html=True)

    for char_id, char_data in CHARACTERS.items():
        is_active = st.session_state.selected_character_id == char_id
        btn_label = f"{char_data['icon']}  {char_data['name']}"
        if st.button(
            btn_label,
            key=f"char_btn_{char_id}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.selected_character_id = char_id
            st.session_state.last_error = None
            st.rerun()

    is_custom_active = st.session_state.selected_character_id == "custom"
    if st.button(
        "✨  Özel Karakter Tasarla",
        key="char_btn_custom",
        use_container_width=True,
        type="primary" if is_custom_active else "secondary",
    ):
        st.session_state.selected_character_id = "custom"
        st.session_state.last_error = None
        st.rerun()

    if is_custom_active:
        with st.container():
            st.session_state.custom_character_name = st.text_input(
                "Karakter Adı",
                value=st.session_state.custom_character_name,
                max_chars=40,
            )
            st.session_state.custom_system_prompt = st.text_area(
                "Karakter Talimatı (System Prompt)",
                value=st.session_state.custom_system_prompt,
                height=110,
                help="Botun nasıl bir üslupla konuşacağını belirleyen talimat.",
            )

    st.markdown('<div class="section-label">💬 Oturum Kontrolü</div>', unsafe_allow_html=True)
    if st.button("🔄 Yeni Sohbet", key="new_chat_btn", use_container_width=True):
        reset_conversation()
        st.toast("Sohbet geçmişi temizlendi, yeni sohbet başlatıldı!", icon="✨")
        st.rerun()

    msg_count = len(st.session_state.messages)
    st.markdown(
        f"""
        <div class="memory-card">
            <strong>🧠 Konuşma Hafızası: {msg_count} mesaj</strong><br>
            Her yeni mesajda tüm konuşma geçmişi ve seçili karakterin talimatı
            (<em>system prompt</em>) paketlenip modele birlikte gönderilir.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-label">⚙️ Model & API Ayarları</div>', unsafe_allow_html=True)
    with st.expander("Servis ve Anahtar Yapılandırması", expanded=not is_ready):
        provider_keys = list(PROVIDERS.keys())
        current_idx = provider_keys.index(st.session_state.provider_id)

        chosen_provider = st.selectbox(
            "Yapay Zeka Sağlayıcısı",
            options=provider_keys,
            index=current_idx,
            format_func=lambda k: str(PROVIDERS[k]["label"]),
        )

        if chosen_provider != st.session_state.provider_id:
            st.session_state.provider_id = chosen_provider
            first_model = str(get_available_models(chosen_provider)[0])
            st.session_state.model_name = first_model
            save_api_key_to_env("DEFAULT_PROVIDER", chosen_provider)
            save_api_key_to_env("DEFAULT_MODEL", first_model)
            st.session_state.last_error = None
            st.rerun()

        available_models = get_available_models(chosen_provider)
        if st.session_state.model_name not in available_models:
            st.session_state.model_name = available_models[0]
        model_idx = available_models.index(st.session_state.model_name)
        chosen_model = st.selectbox(
            "Model",
            options=available_models,
            index=model_idx,
        )
        if chosen_model != st.session_state.model_name:
            st.session_state.model_name = chosen_model
            save_api_key_to_env("DEFAULT_PROVIDER", chosen_provider)
            save_api_key_to_env("DEFAULT_MODEL", chosen_model)
            st.rerun()

        if is_using_live_models(chosen_provider):
            st.caption(f"🟢 Sunucudan **{len(available_models)} güncel model** canlı çekildi.")

        if st.button("🔄 Güncel Modelleri Sunucudan Çek", use_container_width=True):
            clear_models_cache(chosen_provider)
            refreshed = get_available_models(chosen_provider, force_refresh=True)
            st.session_state.model_name = refreshed[0]
            st.toast(f"{len(refreshed)} güncel model listelendi!", icon="⚡")
            st.rerun()

        p_info = PROVIDERS[chosen_provider]
        env_key_name = str(p_info["env_key"])
        key_url = str(p_info["key_url"])

        if bool(p_info["requires_key"]):
            masked_preview = get_masked_key_preview(chosen_provider)
            if masked_preview:
                st.success(
                    f"🔒 **Anahtar Kayıtlı (`{masked_preview}`)**\n\n"
                    "Tekrar girmenize gerek yok; her açılışta otomatik bağlanır."
                )
                show_key_box = st.checkbox(
                    "🔑 Kayıtlı anahtarı değiştirmek istiyorum",
                    key=f"edit_key_{chosen_provider}",
                )
            else:
                st.caption(
                    f"Bu servis için henüz anahtar girilmedi (`{env_key_name}` · [Ücretsiz Anahtar Al ↗]({key_url}))"
                )
                show_key_box = True

            if show_key_box:
                key_input = st.text_input(
                    f"{env_key_name}",
                    type="password",
                    placeholder="API anahtarınızı buraya yapıştırın...",
                )
                if st.button("💾 .env Dosyasına Kalıcı Kaydet", use_container_width=True):
                    if key_input.strip():
                        save_api_key_to_env(env_key_name, key_input)
                        save_api_key_to_env("DEFAULT_PROVIDER", chosen_provider)
                        st.session_state.last_error = None
                        st.success("Kalıcı olarak kaydedildi! Artık her açılışta hazırdır.")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.warning("Lütfen geçerli bir API anahtarı girin.")
        else:
            st.caption("Ollama yerelde ücretsiz çalışır; API anahtarı gerektirmez.")


# ---------------------------------------------------------------------
# 4. ORTA SOHBET ALANI (BAŞLIK, MESAJLAR, YAZIYOR... VE HATA YÖNETİMİ)
# ---------------------------------------------------------------------
active_char = get_active_character()

st.markdown(
    f"""
    <div class="hero-header">
        <div class="hero-left">
            <div class="hero-avatar">{active_char['icon']}</div>
            <div>
                <div class="hero-name-row">
                    <h1 class="hero-name">{html.escape(active_char['name'])}</h1>
                    <span class="hero-role-badge">{html.escape(active_char['role_badge'])}</span>
                </div>
                <p class="hero-tagline">{html.escape(active_char['tagline'])}</p>
            </div>
        </div>
        <div class="hero-model-chip">
            ⚡ {html.escape(st.session_state.model_name)}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("🔍 Seçili Karakterin System Prompt'unu (Talimatını) İncele"):
    st.code(active_char["system_prompt"], language="text")

def format_safe_inline_md(text: str) -> str:
    """Hata mesajlarındaki güvenli kod/kalın vurgularını HTML'e çevirir."""
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


# Karşılama mesajı (her zaman en üstte rehber olarak görünür)
with st.chat_message("assistant", avatar=active_char["icon"]):
    st.markdown('<span class="role-marker-bot"></span>', unsafe_allow_html=True)
    st.markdown(active_char["welcome"])

# Henüz sohbet başlamadıysa tek tıkla örnek mesaj / hafıza testi önerileri
if not st.session_state.messages:
    st.markdown(
        '<div class="starter-section-title">💡 Hızlı Başlangıç (Tıklayarak deneyebilirsiniz):</div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(len(active_char["starters"]))
    for idx, starter_text in enumerate(active_char["starters"]):
        with cols[idx]:
            if st.button(starter_text, key=f"starter_{idx}", use_container_width=True):
                st.session_state.pending_prompt = starter_text
                st.rerun()

# Şimdiye kadarki konuşma geçmişini sırayla ekrana bas
for message in st.session_state.messages:
    role = message["role"]
    avatar_icon = "👤" if role == "user" else message.get("avatar", active_char["icon"])
    marker_cls = "role-marker-user" if role == "user" else "role-marker-bot"
    with st.chat_message(role, avatar=avatar_icon):
        st.markdown(f'<span class="{marker_cls}"></span>', unsafe_allow_html=True)
        st.markdown(message["content"])
        if message.get("timestamp"):
            label = "Sen" if role == "user" else message.get("character_name", active_char["name"])
            st.markdown(
                f'<div class="msg-meta">{html.escape(label)} · {html.escape(message["timestamp"])}</div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------
# 5. MESAJ GÖNDERİMİ (ENTER VEYA GÖNDER BUTONU) & CEVAP ÜRETİMİ
# ---------------------------------------------------------------------
chat_box_prompt = st.chat_input("Mesajınızı yazın... (Enter veya Gönder ile yollayın)")

user_input = chat_box_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if user_input:
    now_str = datetime.now().strftime("%H:%M")
    st.session_state.last_error = None

    # 1. Kullanıcı mesajını geçmişe ekle ve hemen ekranda göster
    user_msg_entry = {
        "role": "user",
        "content": user_input,
        "timestamp": now_str,
    }
    st.session_state.messages.append(user_msg_entry)

    with st.chat_message("user", avatar="👤"):
        st.markdown('<span class="role-marker-user"></span>', unsafe_allow_html=True)
        st.markdown(user_input)
        st.markdown(f'<div class="msg-meta">Sen · {now_str}</div>', unsafe_allow_html=True)

    # 2. Bekleme göstergesi ("yazıyor..." animasyonu + st.spinner)
    assistant_slot = st.empty()
    with assistant_slot.container():
        with st.chat_message("assistant", avatar=active_char["icon"]):
            st.markdown('<span class="role-marker-bot"></span>', unsafe_allow_html=True)
            typing_placeholder = st.empty()
            typing_placeholder.markdown(
                """
                <div class="typing-bubble">
                    <span>yazıyor…</span>
                    <div class="typing-dots"><span></span><span></span><span></span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.spinner(f"{active_char['name']} yanıt hazırlıyor, yazıyor..."):
                llm_result = generate_bot_reply(
                    messages=st.session_state.messages,
                    system_prompt=active_char["system_prompt"],
                    provider_id=st.session_state.provider_id,
                    model_name=st.session_state.model_name,
                )

            typing_placeholder.empty()

            if llm_result.success:
                if (
                    llm_result.model_used
                    and llm_result.provider_used == str(PROVIDERS[st.session_state.provider_id]["label"])
                    and llm_result.model_used != st.session_state.model_name
                ):
                    st.session_state.model_name = llm_result.model_used
                reply_time = datetime.now().strftime("%H:%M")
                st.markdown(llm_result.content)
                meta_suffix = (
                    f" · ⚡ {llm_result.model_used}" if llm_result.model_used else ""
                )
                st.markdown(
                    f'<div class="msg-meta">{html.escape(active_char["name"])} · {reply_time}{html.escape(meta_suffix)}</div>',
                    unsafe_allow_html=True,
                )
                # 3. Bot cevabını konuşma geçmişine ekle (sonraki sorular için hafıza!)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": llm_result.content,
                        "timestamp": reply_time,
                        "character_name": active_char["name"],
                        "avatar": active_char["icon"],
                    }
                )
            else:
                # Hata durumunda uygulama çökmez; boş balon bırakmaz, anlaşılır hata bilgisini kaydeder
                st.session_state.last_error = {
                    "title": llm_result.error_title,
                    "message": llm_result.error_message,
                }

    if not llm_result.success:
        assistant_slot.empty()

# Hata durumu varsa anlaşılır uyarı kutusu ve "Tekrar Dene" butonu göster
if st.session_state.last_error:
    err = st.session_state.last_error
    st.markdown(
        f"""
        <div class="error-banner">
            <div class="error-banner-title">⚠️ {html.escape(err['title'])}</div>
            <div class="error-banner-body">{format_safe_inline_md(err['message'])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    retry_col, dismiss_col, _ = st.columns([2.2, 1.5, 2.3])
    with retry_col:
        if st.button("🔁 Son Mesajı Tekrar Gönder", use_container_width=True):
            if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
                last_user_msg = st.session_state.messages.pop()
                st.session_state.pending_prompt = last_user_msg["content"]
                st.session_state.last_error = None
                st.rerun()
    with dismiss_col:
        if st.button("✖ Uyarıyı Kapat", use_container_width=True):
            st.session_state.last_error = None
            st.rerun()
