# 🚀 Quick Start Guide

## 1️⃣ Kurulum (5 dakika)

```bash
# Gerekli kütüphaneleri yükle
pip install requests python-dotenv

# Eğer Gemini kullanacaksanız (opsiyonel):
pip install google-generativeai
```

## 2️⃣ API Key Ayarla

### OpenRouter (ÜCRETSİZ - Önerilen) 🎉

1. https://openrouter.ai/ adresine git
2. Ücretsiz hesap aç
3. API key oluştur
4. `.env` dosyası oluştur:

```
OPENROUTER_API_KEY=sk-or-v1-xxxxx
```

### Gemini (Ücretli - Alternatif)

1. https://aistudio.google.com/apikey
2. API key al
3. Script'te `USE_OPENROUTER = False` yap
4. `.env`:

```
GEMINI_API_KEY=AIzaSyxxxx
```

## 3️⃣ Çalıştır

```bash
python turkey_data_generator.py
```

## ⚡ Paralel İşlem (3x Hızlı!)

Birden fazla ücretsiz key alıp `.env`'e ekle:

```
OPENROUTER_API_KEY_1=sk-or-v1-key1
OPENROUTER_API_KEY_2=sk-or-v1-key2
OPENROUTER_API_KEY_3=sk-or-v1-key3
```

Script otomatik olarak 3 kategoriyi aynı anda işler! 🚀

## 📊 Ne Kadar Sürer?

- **Tek key**: ~2-3 saat (515 kategori sırayla)
- **3 key**: ~40-60 dakika (3x paralel)
- **5 key**: ~25-35 dakika (5x paralel)

## 🎛️ Önemli Ayarlar

**`turkey_data_generator.py` - Satır 20:**
```python
USE_OPENROUTER = True  # False yaparak Gemini'ye geçebilirsiniz
```

**Model değiştirmek için - Satır 614:**
```python
"openrouter_model": "openrouter/polaris-alpha",  # Değiştirebilirsiniz
```

## 🛑 İşlemi Durdurma

`Ctrl+C` ile güvenle durdurun. Kaldığı yerden devam eder!

## ❓ Sorun mu var?

1. `.env` dosyası doğru mu?
2. API key geçerli mi?
3. İnternet bağlantınız var mı?
4. `python --version` 3.7+ mı?

---

**Başarılar! 🎉**
