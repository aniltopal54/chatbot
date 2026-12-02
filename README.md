# 🤖 Yapay Zeka Sohbet Botu

Python, modern bir **Streamlit** web arayüzü ve çoklu **LLM API** desteği ile geliştirilmiş, konuşma hafızasına ve özelleştirilebilir karakterlere sahip ChatGPT benzeri sohbet uygulaması.

---

## ✨ Öne Çıkan Özellikler

- **Üst Düzey Modern Arayüz:** Gece laciverti (`#0B0D1C`), derin indigo bot balonları ve elektrik yeşili (`#C8F547`) kullanıcı balonlarıyla görsel olarak ayrıştırılmış şık sohbet deneyimi.
- **Tam Konuşma Hafızası (Context Memory):** Yapay zeka modelleri tek başına önceki mesajları hatırlamaz; uygulama her yeni mesajda **şimdiye kadarki tüm konuşma geçmişini + seçili karakterin talimatını (`system prompt`)** paketleyerek modele gönderir. (*"Adım Ali"* dedikten sonra *"Adım neydi?"* testini başarıyla geçer.)
- **5 Hazır Karakter + Özel Karakter Tasarımı:**
  1. 🌱 **Sabırlı Mentör** – Adım adım öğreten, cesaretlendirici ve sıcakkanlı rehber.
  2. ⚡ **Esprili Asistan** – Doğru bilgiyi ince mizah ve yüksek enerjiyle sunan asistan.
  3. 📐 **Disiplinli Hoca** – Akademik titizlikte, net ve yapılandırılmış yanıtlar veren eğitmen.
  4. 💻 **Kıdemli Yazılımcı** – Temiz kod ve yazılım mimarisi odaklı teknik danışman.
  5. 🏛️ **Bilge Filozof** – Sokratesçi sorularla düşündüren derinlikli bilge.
  6. ✨ **Özel Karakter Tasarla** – Kendi karakter adınızı ve `system prompt` talimatınızı anlık olarak oluşturma imkânı.
- **Çoklu Model (API) Desteği:** Google Gemini, Groq, OpenAI (GPT), Anthropic (Claude) ve yerel Ollama modelleriyle çalışır.
- **Bekleme Göstergesi & Güvenli Hata Yönetimi:** Yanıt üretilirken animasyonlu `"yazıyor…"` göstergesi sunar; internet kesintisi, eksik/hatalı API anahtarı veya kota aşımı durumlarında **asla çökmez**, anlaşılır Türkçe hata mesajı ve **"Son Mesajı Tekrar Gönder"** seçeneği gösterir.
- **Güvenli Ortam Yönetimi:** API anahtarları kod içine yazılmaz; `.env` dosyasında saklanır ve `.gitignore` ile GitHub'a yüklenmesi engellenir.

---

## 🧠 Uygulama Nasıl Çalışır?

```text
[Kullanıcı Yazar] ──► [Program Toplar: Tüm Konuşma Geçmişi + System Prompt] ──► [LLM API] ──► [Ekranda Görünür & Hafızaya Eklenir]
```

1. Kullanıcı alt kısımdaki mesaj kutusuna mesajını yazar ve **Enter** tuşuna veya **Gönder** butonuna basar.
2. `app.py` mesajı `st.session_state.messages` geçmişine ekler.
3. `llm_client.py` seçili karakterin `system_prompt` talimatını ve tüm mesaj geçmişini paketleyerek API'ye iletir.
4. Modelin ürettiği cevap ekrana basılır ve bir sonraki soruda hatırlanması için konuşma geçmişine kaydedilir.

---

## 🚀 Kurulum ve Çalıştırma

### 1. Projeyi İndirin ve Klasöre Girin

```bash
git clone https://github.com/aniltopal54/chatbot.git
cd chatbot
```

### 2. Sanal Ortam (`venv`) Oluşturun ve Etkinleştirin

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Gerekli Paketleri Yükleyin

```bash
pip install -r requirements.txt
```

### 4. API Anahtarınızı `.env` Dosyasına Ekleyin

Proje klasöründeki `.env.example` dosyasını kopyalayıp adını `.env` yapın (veya mevcut `.env` dosyasını açın) ve kullanmak istediğiniz servisin anahtarını yapıştırın:

```env
# Seçeneklerden yalnızca birini doldurmanız yeterlidir:
GEMINI_API_KEY=buraya_kendi_anahtarinizi_yazin
GROQ_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

> **İpucu:** Dilerseniz uygulamayı başlattıktan sonra sol yan paneldeki **⚙️ Model & API Ayarları** bölümünden de API anahtarınızı doğrudan `.env` dosyasına kaydedebilirsiniz.
> - Ücretsiz **Google Gemini** anahtarı için: https://aistudio.google.com/apikey
> - Ücretsiz **Groq** anahtarı için: https://console.groq.com/keys
> - Anahtarsız yerel kullanım için: **Ollama** (https://ollama.com)

### 5. Uygulamayı Başlatın

```bash
streamlit run app.py
```
*(Windows'ta alternatif olarak `baslat.bat` dosyasına çift tıklayarak da doğrudan çalıştırabilirsiniz.)*

Tarayıcınızda otomatik olarak `http://localhost:8501` adresinde açılacaktır.

---

## 📁 Proje Dosya Yapısı

```text
yapay-zeka-sohbet-botu/
├── app.py                 # Ana Streamlit web arayüzü ve oturum (hafıza) yönetimi
├── characters.py          # Hazır karakter profilleri ve system prompt tasarımları
├── llm_client.py          # Çoklu API istemcisi (Gemini, Groq, OpenAI, Claude, Ollama) ve hata yakalama
├── styles.py              # Özel karanlık tema, sohbet balonları ve animasyon CSS katmanı
├── .streamlit/config.toml # Streamlit tema yapılandırması
├── requirements.txt       # Python paket bağımlılıkları
├── .env.example           # Örnek ortam değişkenleri şablonu
├── .gitignore             # .env ve venv dosyalarını Git'ten koruyan kurallar
├── PROJE_NOTLARI.md       # Geliştirme sürecinde öğrenilenler, karşılaşılan zorluklar ve çözümler
└── README.md              # Kurulum ve kullanım kılavuzu
```

---

## 🌐 GitHub'a Yükleme Adımları

```bash
git init
git add .
git commit -m "ilk sürüm"
git branch -M main
git remote add origin <github-repo-linkiniz>
git push -u origin main
```

> **Güvenlik Kontrolü:** `.env` dosyası `.gitignore` listesinde olduğu için API anahtarınız GitHub'a **yüklenmez**.

---

## 📝 Proje Notları

Geliştirme sürecinde öğrenilen kavramlar, karşılaşılan teknik sorunlar ve uygulanan çözümler için [PROJE_NOTLARI.md](PROJE_NOTLARI.md) dosyasına göz atabilirsiniz.
