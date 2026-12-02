"""
Üst düzey özel CSS tasarım katmanı.
Sunumdaki gece laciverti (#0B0D1C), derin indigo (#1D2347) ve elektrik limonu (#C8F547)
renk paletini modern glassmorphism tipografiyle birleştirir.
"""


def get_custom_css() -> str:
    return """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {
        --bg-canvas: #0B0D1C;
        --bg-sidebar: #10142A;
        --bg-card: rgba(26, 32, 68, 0.72);
        --bg-bot-bubble: #1E244B;
        --bg-user-bubble: #C8F547;
        --text-primary: #F3F6FF;
        --text-secondary: #9CA6CC;
        --text-dark: #0B0D1C;
        --accent-lime: #C8F547;
        --accent-lime-hover: #D6FF5E;
        --accent-indigo: #6366F1;
        --border-subtle: rgba(255, 255, 255, 0.08);
        --border-lime: rgba(200, 245, 71, 0.38);
    }

    /* Genel Sayfa Arka Planı & Font */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .stApp {
        background:
            radial-gradient(circle at 88% 8%, rgba(200, 245, 71, 0.07) 0%, transparent 36%),
            radial-gradient(circle at 12% 85%, rgba(99, 102, 241, 0.10) 0%, transparent 40%),
            #0B0D1C !important;
        color: var(--text-primary);
    }

    /* Üst Streamlit barını sadeleştir (menü erişimini koruyarak) */
    header[data-testid="stHeader"] {
        background: rgba(11, 13, 28, 0.65) !important;
        backdrop-filter: blur(12px);
    }

    /* Ana İçerik Konteyner Genişliği */
    .block-container {
        max-width: 920px !important;
        padding-top: 2rem !important;
        padding-bottom: 6.5rem !important;
    }

    /* ================= YAN PANEL (SIDEBAR) ================= */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0E1226 0%, #121733 100%) !important;
        border-right: 1px solid var(--border-subtle) !important;
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2rem !important;
    }

    .sidebar-brand {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid var(--border-subtle);
        border-radius: 16px;
        padding: 16px 18px;
        margin-bottom: 18px;
    }

    .sidebar-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--accent-lime);
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 4px;
    }

    .sidebar-title {
        font-size: 1.22rem;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: -0.02em;
        line-height: 1.25;
        margin-bottom: 10px;
    }

    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        font-size: 0.74rem;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 999px;
    }

    .status-ready {
        background: rgba(200, 245, 71, 0.14);
        color: var(--accent-lime);
        border: 1px solid rgba(200, 245, 71, 0.32);
    }

    .status-warn {
        background: rgba(251, 191, 36, 0.14);
        color: #FCD34D;
        border: 1px solid rgba(251, 191, 36, 0.32);
    }

    .section-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.74rem;
        font-weight: 600;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin: 14px 0 8px 2px;
    }

    /* Yan Paneldeki Karakter Seçim Butonları */
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: var(--accent-lime) !important;
        color: var(--text-dark) !important;
        border: 1.5px solid var(--accent-lime) !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 0.62rem 0.95rem !important;
        justify-content: flex-start !important;
        text-align: left !important;
        box-shadow: 0 6px 20px rgba(200, 245, 71, 0.22) !important;
        transition: all 0.18s ease !important;
    }

    section[data-testid="stSidebar"] .stButton > button[kind="primary"] p {
        color: var(--text-dark) !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        background: #1B2147 !important;
        color: #E5EBFF !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        font-weight: 500 !important;
        padding: 0.62rem 0.95rem !important;
        justify-content: flex-start !important;
        text-align: left !important;
        transition: all 0.18s ease !important;
    }

    section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
        background: #242C5E !important;
        border-color: rgba(200, 245, 71, 0.45) !important;
        transform: translateX(2px);
    }

    /* Yeni Sohbet Özel Çerçeveli Butonu (Slide 3 tasarımıyla birebir) */
    section[data-testid="stSidebar"] .st-key-new_chat_btn button {
        background: rgba(200, 245, 71, 0.06) !important;
        color: var(--accent-lime) !important;
        border: 1.5px solid var(--accent-lime) !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        justify-content: center !important;
        text-align: center !important;
        padding: 0.65rem 1rem !important;
    }

    section[data-testid="stSidebar"] .st-key-new_chat_btn button p {
        color: var(--accent-lime) !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"] .st-key-new_chat_btn button:hover {
        background: var(--accent-lime) !important;
        color: var(--text-dark) !important;
        box-shadow: 0 6px 22px rgba(200, 245, 71, 0.25) !important;
    }

    section[data-testid="stSidebar"] .st-key-new_chat_btn button:hover p {
        color: var(--text-dark) !important;
    }

    /* Hafıza Bilgi Kartı */
    .memory-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        padding: 12px 14px;
        margin-top: 14px;
        font-size: 0.80rem;
        color: var(--text-secondary);
        line-height: 1.45;
    }

    .memory-card strong {
        color: #FFFFFF;
    }

    /* ================= ÜST KARAKTER BAŞLIK KARTI ================= */
    .hero-header {
        background: linear-gradient(135deg, rgba(30, 36, 75, 0.88) 0%, rgba(19, 23, 49, 0.92) 100%);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 20px;
        padding: 20px 24px;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        backdrop-filter: blur(14px);
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.28);
    }

    .hero-left {
        display: flex;
        align-items: center;
        gap: 16px;
    }

    .hero-avatar {
        width: 54px;
        height: 54px;
        border-radius: 16px;
        background: rgba(200, 245, 71, 0.14);
        border: 1px solid rgba(200, 245, 71, 0.35);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.7rem;
        flex-shrink: 0;
    }

    .hero-name-row {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
    }

    .hero-name {
        font-size: 1.25rem;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
        letter-spacing: -0.02em;
    }

    .hero-role-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.70rem;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
        background: rgba(200, 245, 71, 0.15);
        color: var(--accent-lime);
        border: 1px solid rgba(200, 245, 71, 0.3);
    }

    .hero-tagline {
        font-size: 0.88rem;
        color: var(--text-secondary);
        margin: 4px 0 0 0;
    }

    .hero-model-chip {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.73rem;
        color: #C7D2FE;
        background: rgba(99, 102, 241, 0.14);
        border: 1px solid rgba(99, 102, 241, 0.30);
        padding: 6px 12px;
        border-radius: 10px;
        white-space: nowrap;
    }

    /* ================= SOHBET BALONLARI ================= */
    .role-marker-user, .role-marker-bot {
        display: none !important;
    }

    div[data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 0.4rem 0 !important;
        gap: 0.75rem !important;
        align-items: flex-end !important;
    }

    /* Kullanıcı mesajını sağa hizala ve elektrik limonu (#C8F547) balon uygula */
    div[data-testid="stChatMessage"]:has(.role-marker-user) {
        flex-direction: row-reverse !important;
        justify-content: flex-start !important;
    }

    div[data-testid="stChatMessage"]:has(.role-marker-user) div[data-testid="stChatMessageContent"] {
        background: var(--bg-user-bubble) !important;
        color: var(--text-dark) !important;
        border-radius: 20px 20px 4px 20px !important;
        padding: 13px 18px !important;
        max-width: 76% !important;
        width: fit-content !important;
        flex: 0 1 auto !important;
        margin: 0 !important;
        box-shadow: 0 8px 24px rgba(200, 245, 71, 0.20) !important;
    }

    div[data-testid="stChatMessage"]:has(.role-marker-user) div[data-testid="stChatMessageContent"] p,
    div[data-testid="stChatMessage"]:has(.role-marker-user) div[data-testid="stChatMessageContent"] li,
    div[data-testid="stChatMessage"]:has(.role-marker-user) div[data-testid="stChatMessageContent"] .msg-meta {
        color: var(--text-dark) !important;
        font-weight: 600 !important;
    }

    /* Bot mesajını sola hizala ve derin indigo (#212854) balon uygula */
    div[data-testid="stChatMessage"]:has(.role-marker-bot) {
        flex-direction: row !important;
        justify-content: flex-start !important;
    }

    div[data-testid="stChatMessage"]:has(.role-marker-bot) div[data-testid="stChatMessageContent"] {
        background: linear-gradient(145deg, #222958 0%, #191F42 100%) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        border-radius: 20px 20px 20px 4px !important;
        padding: 14px 20px !important;
        max-width: 84% !important;
        width: fit-content !important;
        flex: 0 1 auto !important;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28) !important;
    }

    .error-banner-body code {
        background: rgba(0, 0, 0, 0.35);
        color: #FDE68A;
        padding: 2px 6px;
        border-radius: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem;
    }

    .msg-meta {
        font-size: 0.70rem;
        opacity: 0.65;
        margin-top: 6px;
        font-family: 'JetBrains Mono', monospace;
    }

    /* ================= YAZIYOR... BEKLEME ANİMASYONU ================= */
    .typing-bubble {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 4px 6px;
        color: #D5DCFF;
        font-style: italic;
        font-size: 0.92rem;
    }

    .typing-dots {
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }

    .typing-dots span {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--accent-lime);
        display: inline-block;
        animation: bounceDot 1.3s infinite ease-in-out both;
    }

    .typing-dots span:nth-child(1) { animation-delay: -0.32s; }
    .typing-dots span:nth-child(2) { animation-delay: -0.16s; }

    @keyframes bounceDot {
        0%, 80%, 100% { transform: scale(0.45); opacity: 0.4; }
        40% { transform: scale(1.0); opacity: 1; }
    }

    /* ================= HATA DURUMU KARTI ================= */
    .error-banner {
        background: linear-gradient(135deg, rgba(127, 29, 29, 0.38) 0%, rgba(69, 10, 10, 0.52) 100%);
        border: 1px solid rgba(248, 113, 113, 0.45);
        border-left: 4px solid #F87171;
        border-radius: 16px;
        padding: 16px 20px;
        margin: 14px 0;
        color: #FEE2E2;
    }

    .error-banner-title {
        font-weight: 700;
        font-size: 0.98rem;
        color: #FCA5A5;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .error-banner-body {
        font-size: 0.88rem;
        line-height: 1.55;
        color: #FECACA;
    }

    /* ================= HIZLI BAŞLANGIÇ ÖNERİ BUTONLARI ================= */
    .starter-section-title {
        font-size: 0.80rem;
        color: var(--text-secondary);
        margin: 14px 0 8px 4px;
        font-weight: 600;
    }

    .main .stButton > button {
        background: rgba(30, 36, 75, 0.65) !important;
        color: #E2E8FF !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        border-radius: 12px !important;
        font-size: 0.83rem !important;
        padding: 0.6rem 0.9rem !important;
        height: auto !important;
        min-height: 54px !important;
        white-space: normal !important;
        line-height: 1.35 !important;
        transition: all 0.18s ease !important;
    }

    .main .stButton > button p {
        white-space: normal !important;
        line-height: 1.35 !important;
    }

    .main .stButton > button:hover {
        border-color: var(--accent-lime) !important;
        background: rgba(200, 245, 71, 0.10) !important;
        color: #FFFFFF !important;
        transform: translateY(-1px);
    }

    /* ================= ALTTAKİ MESAJ KUTUSU VE GÖNDER BUTONU ================= */
    div[data-testid="stBottom"] > div {
        background: linear-gradient(180deg, rgba(11, 13, 28, 0) 0%, #0B0D1C 35%) !important;
    }

    div[data-testid="stChatInput"] {
        background: #151A36 !important;
        border: 1.5px solid rgba(255, 255, 255, 0.13) !important;
        border-radius: 16px !important;
        padding: 4px 6px !important;
        box-shadow: 0 12px 34px rgba(0, 0, 0, 0.45) !important;
    }

    div[data-testid="stChatInput"]:focus-within {
        border-color: var(--accent-lime) !important;
        box-shadow: 0 0 0 3px rgba(200, 245, 71, 0.16), 0 12px 34px rgba(0, 0, 0, 0.45) !important;
    }

    button[data-testid="stChatInputSubmitButton"] {
        background: var(--accent-lime) !important;
        color: var(--text-dark) !important;
        border-radius: 11px !important;
        width: auto !important;
        min-width: 88px !important;
        height: 38px !important;
        padding: 0 14px !important;
        margin: 3px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        font-weight: 700 !important;
        transition: all 0.16s ease !important;
    }

    button[data-testid="stChatInputSubmitButton"]::before {
        content: "Gönder";
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.84rem;
        font-weight: 800;
        color: #0B0D1C;
    }

    button[data-testid="stChatInputSubmitButton"] svg {
        fill: #0B0D1C !important;
        color: #0B0D1C !important;
        width: 15px !important;
        height: 15px !important;
    }

    button[data-testid="stChatInputSubmitButton"]:hover {
        background: var(--accent-lime-hover) !important;
        transform: scale(1.02);
    }

    @media (max-width: 640px) {
        .hero-header {
            flex-direction: column;
            align-items: flex-start;
        }
    }
    </style>
    """
