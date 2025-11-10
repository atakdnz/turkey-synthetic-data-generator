# 🇹🇷 Türkiye Sentetik Veri Üretici (Batch Mode)

Gemini 2.5 Flash kullanarak Türkiye hakkında instruction tuning için sentetik veri üreten Python scripti. **Her API çağrısı 10 farklı soru-cevap çifti üretir** - çok daha hızlı ve ucuz!

## 📋 Özellikler

- ✅ 515 farklı kategori (Tarih, Coğrafya, Kültür, Yemek, Din, Dil, Ekonomi, vb.)
- ✅ **Batch mode**: Her kategoriden 10 veri tek seferde üretilir
- ✅ Gemini hem soruları hem cevapları oluşturur (sıfırdan veri üretimi)
- ✅ Her veri "analysis" + "assistantfinal" formatında (thinking model için)
- ✅ Güçlü regex parsing (LLM yanıtlarını güvenilir şekilde parse eder)
- ✅ İlerleme takibi (kesinti durumunda kaldığı yerden devam eder)
- ✅ Otomatik retry mekanizması (3 deneme)

## 🚀 Kurulum

### 1. Gerekli kütüphaneleri yükleyin:

```bash
pip install -r requirements.txt
```

### 2. API Key alın:

https://aistudio.google.com/apikey adresinden Google Gemini API key'inizi alın.

### 3. .env dosyası oluşturun:

```bash
copy .env.example .env
```

Sonra `.env` dosyasını açın ve API key'inizi ekleyin:

```
GEMINI_API_KEY=AIzaSy...
```

## ▶️ Çalıştırma

```bash
python turkey_data_generator.py
```

Script otomatik olarak:
- 515 kategoriyi sırayla işler
- Her kategori için 10 farklı Q&A üretir
- Her kategoriden sonra kaydeder
- Hata durumunda 3 kez dener

## 📊 Beklenen Sonuç

- **Toplam API çağrısı**: 515 (her kategori = 1 çağrı)
- **Toplam veri**: ~5,150 (515 kategori × ~10 veri)
- **Süre**: ~30-45 dakika
- **Maliyet**: ~$0.50-0.80

### Önceki yaklaşıma göre:
- ⚡ **10x daha hızlı** (515 API çağrısı yerine 5,150)
- 💰 **10x daha ucuz**
- 🎯 **Daha çeşitli** (Gemini 10 veriyi birden görüp farklılaştırıyor)

## 📁 Çıktı Dosyaları

Script 2 dosya oluşturur:

1. **`turkey_dataset.json`** - Üretilen eğitim verisi (JSON array)
2. **`generation_progress.json`** - İlerleme takibi

### Veri Formatı Örneği:

```json
{
  "text": "<start_of_turn>system\\nSen, kullanıcının taleplerini anlayıp detaylı ve profesyonel cevaplar üreten bir yapay zeka asistanısın.<end_of_turn>\\n<start_of_turn>user\\nOsmanlı İmparatorluğu'nun kuruluş dönemi hakkında bilgi veriniz<end_of_turn>\\n<start_of_turn>model\\nanalysis\\nKullanıcı Osmanlı İmparatorluğu'nun kuruluş dönemi hakkında bilgi istiyor...\\nassistantfinal\\nOsmanlı İmparatorluğu, 1299 yılında Osman Gazi tarafından...\\n<end_of_turn>"
}
```

## 🎯 Nasıl Çalışır?

### Eski Yaklaşım (Yavaş):
```
1 kategori → 10 soru → 10 API çağrısı → 10 veri
515 kategori = 5,150 API çağrısı 😱
```

### Yeni Yaklaşım (Batch Mode - Hızlı):
```
1 kategori → 1 API çağrısı → Gemini 10 farklı Q&A üretir → 10 veri
515 kategori = 515 API çağrısı 🚀
```

## 🔧 Nasıl Üretiyor?

1. **Kategori gönderilir**: "Osmanlı İmparatorluğu tarihi"
2. **Gemini düşünür**: Bu kategori için 10 farklı soru-cevap üretelim
3. **Çeşitlilik sağlar**: Açıklama, karşılaştırma, tarihsel analiz, örnekler, vb.
4. **Formatlı döner**:
   ```
   ===ENTRY_START===
   QUESTION: [Soru]
   ANALYSIS: [Düşünme süreci]
   ANSWER: [Detaylı cevap]
   ===ENTRY_END===
   ```
5. **Script parse eder**: Güçlü regex ile 10 veriyi ayırır
6. **Training formatına dönüştürür**: Her veriyi Gemini formatında kaydeder

## 🛡️ Güçlü Regex Parsing

Script iki seviye parsing kullanır:

1. **Standart pattern**: `===ENTRY_START===` ... `===ENTRY_END===` arası
2. **Fallback pattern**: Daha esnek, başlık bazlı parsing

Geçmişte LLM parsing sorunları yaşadıysanız, bu script çözüm sunar!

## ⚙️ Ayarlar

`CONFIG` sözlüğünde değiştirebilirsiniz:

```python
ENTRIES_PER_CATEGORY = 10  # Her kategoriden kaç veri (önerilen: 10)

CONFIG = {
    "model_name": "gemini-2.5-flash-preview-09-2025",
    "temperature": 0.9,  # Yüksek çeşitlilik için
    "output_file": "turkey_dataset.json",
    "progress_file": "generation_progress.json",
    "system_prompt": "Sen, kullanıcının taleplerini...",
}
```

## 🛠️ Sorun Giderme

### API Key Hatası
```
ValueError: GEMINI_API_KEY .env dosyasında bulunamadı!
```
→ `.env` dosyası oluşturun ve API key ekleyin.

### Parse Hatası
```
⚠️ Yetersiz veri parse edildi: 3/10
```
→ Script otomatik retry yapar. Eğer 3 denemede de başarısız olursa kategoriyi atlar.

### Rate Limit
```
429 Resource Exhausted
```
→ `time.sleep(2)` değerini artırın (satır 838).

## 💡 İpuçları

1. **Kesinti olursa**: Script `generation_progress.json` sayesinde kaldığı yerden devam eder
2. **Hata kontrolü**: Her kategoriden sonra kaydeder, veri kaybı olmaz
3. **İlerleme takibi**: Terminal'de hangi kategoride olduğunu gösterir
4. **Çeşitlilik**: Gemini 10 veriyi birden gördüğü için hepsini farklılaştırır

## 📈 Performans

| Metrik | Değer |
|--------|-------|
| Toplam Kategori | 515 |
| Her Kategoriden | ~10 veri |
| Toplam Veri | ~5,150 |
| API Çağrısı | 515 |
| Süre | ~30-45 dk |
| Maliyet | ~$0.50-0.80 |

## 📝 Notlar

- Script her kategoriyi sırayla işler (progress tracking için)
- Minimum 5 veri parse edilmezse kategori retry edilir
- Gemini bazen 8-12 veri döndürür, hepsi kabul edilir
- Fine-tuning için Google AI Studio, Vertex AI veya diğer platformlarda kullanılabilir

---

**İyi çalışmalar! 🚀**
