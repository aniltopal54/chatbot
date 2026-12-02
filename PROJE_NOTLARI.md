# 📓 Proje Notları: Yapay Zeka Sohbet Botu

Bu doküman, **Proje 1 – Yapay Zeka Sohbet Botu** geliştirilirken öğrenilen temel kavramları, geliştirme sırasında karşılaşılan zorlukları ve bu sorunların nasıl çözüldüğünü özetlemektedir.

---

## 1. Neler Öğrendim?

### 🧠 1.1. Yapay Zeka Modellerinde "Hafıza" Mekanizması
- Büyük dil modellerinin (LLM) API üzerinden çağrıldığında **durumsuz (stateless)** çalıştığını, yani her isteği sıfırdan değerlendirdiğini öğrendim.
- Botun kullanıcının adını (*"Merhaba, adım Ali"* → *"Adım neydi?"*) ve önceki mesajlarını hatırlayabilmesi için `st.session_state.messages` listesinde tüm geçmişi tutup her API isteğinde baştan sona yeniden paketleyerek göndermek gerektiğini uygulamalı olarak deneyimledim.

### 🎭 1.2. System Prompt (Sistem Talimatı) ile Karakter Tasarımı
- Aynı yapay zeka modelinin yalnızca `system prompt` değiştirilerek tamamen farklı bir kişiliğe (**Sabırlı Mentör**, **Esprili Asistan**, **Disiplinli Hoca**, **Kıdemli Yazılımcı**, **Bilge Filozof**) bürünebildiğini gördüm.
- Etkili bir system prompt yazarken rol tanımı, konuşma tonu, cevap formatı ve sınırların net çizilmesinin çıktı kalitesini doğrudan artırdığını öğrendim.

### 🔐 1.3. Ortam Değişkenleri (`.env`) ve Güvenlik
- API anahtarlarının kaynak koda (`app.py` vb.) açık şekilde yazılmasının ciddi bir güvenlik açığı oluşturduğunu öğrendim.
- `python-dotenv` kütüphanesi ile anahtarları `.env` dosyasından okumayı, `.gitignore` dosyasına `.env` ve `venv/` ekleyerek gizli bilgilerin GitHub'a sızmasını önlemeyi ve diğer geliştiriciler için `.env.example` şablonu bırakmayı öğrendim.

### 🎨 1.4. Streamlit'te Durum Yönetimi ve Özel Tasarım
- Streamlit'in her kullanıcı etkileşiminde (buton tıklaması, mesaj gönderimi) betiği yukarıdan aşağıya yeniden çalıştırdığını (`rerun` döngüsü) ve bu nedenle verileri korumak için `st.session_state` yapısının kritik olduğunu kavradım.
- Standart bileşenleri (`st.chat_message`, `st.chat_input`, `st.spinner`) özel CSS kurallarıyla zenginleştirerek kullanıcı ve bot balonlarını görsel olarak net biçimde ayırmayı öğrendim.

---

## 2. Nerede Takıldım ve Nasıl Çözdüm?

### 🛠️ Sorun 1: Sayfa Yenilendiğinde (Rerun) Önceki Mesajların Kaybolması
- **Takıldığım Nokta:** İlk denemelerde mesajları normal bir Python listesinde (`messages = []`) tuttuğumda, her yeni mesaj gönderildiğinde betik yeniden çalıştığı için liste sıfırlanıyor ve bot önceki konuşmayı unutuyordu.
- **Çözüm:** Konuşma geçmişini `st.session_state.messages` içinde saklayacak bir `init_session_state()` fonksiyonu yazdım. Sadece **"Yeni Sohbet"** butonuna basıldığında bu listeyi temizleyerek hafızanın oturum boyunca korunmasını sağladım.

### 🛠️ Sorun 2: Kullanıcı ve Bot Balonlarının Görsel Olarak Ayrıştırılması
- **Takıldığım Nokta:** Streamlit'in varsayılan `st.chat_message` bileşeninde hem kullanıcı hem de bot mesajları sola yaslı ve birbirine çok yakın arka plan renkleriyle görünüyordu. Ayrıca özel emoji avatar kullanıldığında iç DOM sınıfları değişebiliyordu.
- **Çözüm:** Mesaj kapsayıcılarının içine görünmez rol işaretleyicileri (`role-marker-user` ve `role-marker-bot`) ekleyip modern CSS `:has()` seçicisiyle kullanıcı mesajlarını **sağa hizalı elektrik yeşili (`#C8F547`)**, bot mesajlarını ise **sola hizalı derin indigo (`#222958`)** balonlar haline getirdim. Ayrıca alt mesaj kutusundaki gönderme ikonunu CSS ile belirgin bir **"Gönder"** butonuna dönüştürdüm.

### 🛠️ Sorun 3: Eksik API Anahtarı veya İnternet Kesintisinde Uygulamanın Çökmesi
- **Takıldığım Nokta:** `.env` dosyası boş bırakıldığında, yanlış API anahtarı girildiğinde, hız limitine (`429 Rate Limit`) takıldığında ya da internet kesildiğinde ekranda karmaşık Python hata izleri (`Traceback`) çıkıyordu.
- **Çözüm:** API iletişimini `llm_client.py` katmanında izole ettim ve `LLMResponse` veri sınıfını tasarladım. `requests.exceptions.ConnectionError`, `Timeout` ve HTTP durum kodlarını (`401/403`, `429`, `500+`) yakalayarak uygulamanın çökmesini tamamen engelledim. Bunun yerine kullanıcıya Türkçe, anlaşılır bir uyarı kartı ve tek tıkla **"Son Mesajı Tekrar Gönder"** butonu sundum.

### 🛠️ Sorun 4: Farklı API Sağlayıcılarının Farklı Veri Formatları Beklemesi
- **Takıldığım Nokta:** Google Gemini konuşma geçmişinde `user`/`model` rollerini ve ayrı `system_instruction` alanını beklerken, OpenAI ve Groq `system`/`user`/`assistant` rollerini, Anthropic Claude ise ayrı `system` parametresini bekliyordu.
- **Çözüm:** Uygulama içinde tek bir standart geçmiş formatı (`user` ve `assistant`) tutup `llm_client.py` içinde her sağlayıcıya özel dönüştürücü yardımcı fonksiyonlar (`_call_gemini`, `_call_openai_compatible`, `_call_anthropic`, `_call_ollama`) yazdım. Böylece tek bir arayüz üzerinden 5 farklı yapay zeka sağlayıcısını sorunsuz destekledim.
