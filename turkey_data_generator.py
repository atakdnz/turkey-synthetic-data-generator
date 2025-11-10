"""
Türkiye Hakkında Sentetik Veri Üretici
OpenRouter (free models) veya Gemini API kullanarak instruction tuning için veri üretir
Her API çağrısı N farklı soru-cevap çifti üretir (ağırlığa göre)
"""

import json
import os
import re
import time
import requests
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from collections import Counter

# .env dosyasından API key'i yükle
load_dotenv()

# ===== HİZMET SEÇİMİ =====
USE_OPENROUTER = True  # True = OpenRouter, False = Gemini

# Gemini için import (sadece gerektiğinde)
if not USE_OPENROUTER:
    import google.generativeai as genai

# ===== KATEGORİLERİ YÜKLE =====
from categories import turkey_categories

# ===== YAPILANDIRMA =====
CONFIG = {
    # OpenRouter için
    "openrouter_model": "openrouter/polaris-alpha",
    "openrouter_url": "https://openrouter.ai/api/v1/chat/completions",

    # Gemini için
    "gemini_model": "gemini-2.5-flash-preview-09-2025",

    # Genel
    "temperature": 0.9,
    "output_file": "turkey_dataset.json",
    "progress_file": "generation_progress.json",
    "system_prompt": "Sen, kullanıcının taleplerini anlayıp detaylı ve profesyonel cevaplar üreten bir yapay zeka asistanısın.",
}

def load_api_keys():
    """
    .env dosyasından API key'leri yükle
    OpenRouter: OPENROUTER_API_KEY veya OPENROUTER_API_KEY_1, OPENROUTER_API_KEY_2...
    Gemini: GEMINI_API_KEY veya GEMINI_API_KEY_1, GEMINI_API_KEY_2...
    """
    api_keys = []

    if USE_OPENROUTER:
        # OpenRouter key'lerini yükle
        single_key = os.getenv("OPENROUTER_API_KEY")
        if single_key:
            api_keys.append(single_key)

        idx = 1
        while True:
            key = os.getenv(f"OPENROUTER_API_KEY_{idx}")
            if key:
                api_keys.append(key)
                idx += 1
            else:
                break

        if not api_keys:
            raise ValueError("Hiç OPENROUTER_API_KEY bulunamadı! .env dosyasında OPENROUTER_API_KEY veya OPENROUTER_API_KEY_1, OPENROUTER_API_KEY_2... tanımlayın.")
    else:
        # Gemini key'lerini yükle
        single_key = os.getenv("GEMINI_API_KEY")
        if single_key:
            api_keys.append(single_key)

        idx = 1
        while True:
            key = os.getenv(f"GEMINI_API_KEY_{idx}")
            if key:
                api_keys.append(key)
                idx += 1
            else:
                break

        if not api_keys:
            raise ValueError("Hiç GEMINI_API_KEY bulunamadı! .env dosyasında GEMINI_API_KEY veya GEMINI_API_KEY_1, GEMINI_API_KEY_2... tanımlayın.")

    print(f"✅ {len(api_keys)} API key yüklendi ({'OpenRouter' if USE_OPENROUTER else 'Gemini'})")
    return api_keys

def setup_model(api_key):
    """API key ile model oluştur (OpenRouter veya Gemini)"""
    if USE_OPENROUTER:
        # OpenRouter için sadece API key döndür (requests ile kullanılacak)
        return {"api_key": api_key, "type": "openrouter"}
    else:
        # Gemini model oluştur
        genai.configure(api_key=api_key)
        generation_config = {
            "temperature": CONFIG["temperature"],
            "top_p": 0.95,
            "top_k": 64,
            "max_output_tokens": 16384,
        }
        model = genai.GenerativeModel(
            model_name=CONFIG["gemini_model"],
            generation_config=generation_config,
        )
        return {"model": model, "type": "gemini"}

def load_progress():
    """İlerleme durumunu yükle"""
    if Path(CONFIG["progress_file"]).exists():
        with open(CONFIG["progress_file"], "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "completed_categories": [],
        "total_generated": 0,
        "last_update": None
    }

def save_progress(progress):
    """İlerleme durumunu kaydet"""
    progress["last_update"] = datetime.now().isoformat()
    with open(CONFIG["progress_file"], "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

def load_existing_dataset():
    """Mevcut veri setini yükle"""
    if Path(CONFIG["output_file"]).exists():
        with open(CONFIG["output_file"], "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_dataset(dataset):
    """Veri setini kaydet"""
    with open(CONFIG["output_file"], "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

def create_batch_prompt(category, num_entries):
    """Kategori için belirtilen sayıda farklı Q&A üretecek prompt oluştur"""
    prompt = f"""Sen Türkiye hakkında uzman bir yapay zeka asistanısın. Senin görevin "{category}" kategorisi hakkında instruction tuning için {num_entries} FARKLI, KALİTELİ eğitim verisi oluşturmak.

KRİTİK KURALLAR - ASLA IHLAL ETME:
1. Her veri için hem soruyu hem cevabı sen oluşturacaksın
2. {num_entries} soru birbirinden TAMAMEN FARKLI konulara değinmeli (çeşitlilik çok önemli!)
3. Sorular farklı türlerde olmalı: açıklama, karşılaştırma, örnek verme, analiz, tanımlama, tarihsel açıklama, önem analizi, vb.
4. Her cevap için ÖNCE "analysis" bölümünde düşünme süreci (3-5 cümle), SONRA "assistantfinal" bölümünde asıl cevap
5. Tüm içerik Türkçe olmalı
6. Cevaplar anlamlı, doğru, DETAYLI ve eğitici olmalı
7. Markdown formatı kullan (başlıklar, maddeler, kalın yazı)

⚠️ UZUNLUK VE ÇEŞİTLİLİK - ÇOK ÖNEMLİ:
**HEDEF ORTALAMA: 2000 karakter** (ANALYSIS + ANSWER toplamı)

ANCAK geniş varyasyon ZORUNLU - 3 TİP SORU OLUŞTUR:
- 🔵 **Kısa/Basit sorular** (~%20-30): **500-900 karakter**
  - ANALYSIS: 10-15 kelime, ANSWER: 30-60 kelime
  - Örnek: "Ankara hangi yılda başkent oldu?", "İzmir nerede?"

- 🟡 **Orta detaylı sorular** (~%40-50): **1800-2500 karakter**
  - ANALYSIS: 25-35 kelime, ANSWER: 100-140 kelime
  - Örnek: "Atatürk'ün inkılaplarını açıklar mısın?"

- 🔴 **ÇOK DETAYLI/Derin sorular** (~%30-40): **3500-6000 karakter**
  - ANALYSIS: 50-70 kelime, ANSWER: 200-350 kelime, KAPSAMLI markdown yapısı
  - Örnek: "Osmanlı İmparatorluğu'nun 300 yıllık yükseliş ve çöküş sürecini siyasi, ekonomik, sosyal ve kültürel boyutlarıyla analiz et"
  - Bu tip sorularda: çok detaylı alt başlıklar, maddeler, tarihler, karşılaştırmalar, örnekler ZORUNLU!

**KRİTİK**: Uzun sorularda (🔴) gerçekten DETAYLI, KAPSAMLI, ÇOK BOYUTLU cevaplar ver - 4000-6000 karakter normal!
- Markdown yapısı kullan (##, ###, -, **, liste)
- Tarihler, rakamlar, özel isimler, örnekler ekle

ÇOK ÖNEMLİ FORMAT:
Her veriyi şu şekilde ayır:

===ENTRY_START===
QUESTION: [Soruyu yaz - basit veya kompleks olabilir]
ANALYSIS: [Düşünme sürecini yaz - sorunun karmaşıklığına göre 15-50 kelime]
ANSWER: [Cevabı yaz - sorunun gerektirdiği kadar detay, 50-150 kelime arası]
===ENTRY_END===

🔴 ÇOK ÖNEMLİ - MUTLAKA OKUMALSIN:
Şimdi "{category}" kategorisi için EKSIKSIZ TAM {num_entries} ADET veri oluştur.

⛔ DURMAK YASAK: {num_entries}. veriyi tamamlamadan ASLA durma!
⛔ SAYMAK ZORUNLU: Her veriyi numaralandır (1/{num_entries}, 2/{num_entries}... {num_entries}/{num_entries}) böylece kaçta olduğunu takip et!
⛔ EKSİK BİTİRME: {num_entries} adetten az veri oluşturursan bu görev BAŞARISIZ sayılır ve tekrar etmen gerekir!
⛔ UZUNLUK ÇEŞİTLİLİĞİ ZORUNLU - 3 KATEGORİ OLUŞTUR:
  - %20-30'u KISA: 500-900 karakter
  - %40-50'si ORTA: 1800-2500 karakter
  - %30-40'ı ÇOK DETAYLI/UZUN: 3500-6000 karakter (bu çok önemli - ihmal etme!)
  - Uzun sorularda çok kapsamlı, çok detaylı, alt başlıklı cevaplar ver
  - HER ENTRY FARKLI UZUNLUKTA OLMALI!

Her veri ===ENTRY_START=== ile başlamalı ve ===ENTRY_END=== ile bitmeli.

ŞİMDİ BAŞLA - {num_entries} TAM VERİ OLUŞTUR:"""

    return prompt

def parse_batch_response(response_text):
    """Model yanıtından ayrı Q&A çiftlerini ultra-esnek şekilde parse et - hiçbir veri kaçmasın"""
    all_entries = []

    # APPROACH 1: ENTRY_START bazlı split (delimiter varsa)
    if '===ENTRY_START===' in response_text:
        entry_blocks = response_text.split('===ENTRY_START===')[1:]  # İlk boş parçayı atla

        for block in entry_blocks:
            # Her bloktaki QUESTION, ANALYSIS, ANSWER'ı bul - ultra esnek regex
            # QUESTION: içerikten sonra ANALYSIS ya da herhangi başlık gelene kadar her şey
            q_match = re.search(r'QUESTION\s*:?\s*(.*?)(?=\s*ANALYSIS\s*:|\s*$)', block, re.DOTALL | re.IGNORECASE)
            a_match = re.search(r'ANALYSIS\s*:?\s*(.*?)(?=\s*ANSWER\s*:|\s*$)', block, re.DOTALL | re.IGNORECASE)
            ans_match = re.search(r'ANSWER\s*:?\s*(.*?)(?=\s*===ENTRY_END===|\s*$)', block, re.DOTALL | re.IGNORECASE)

            if q_match and a_match and ans_match:
                all_entries.append((
                    q_match.group(1).strip(),
                    a_match.group(1).strip(),
                    ans_match.group(1).strip()
                ))

    # APPROACH 2: QUESTION başlıklarını takip et (delimiter olmasa bile)
    if len(all_entries) == 0:
        # Tüm QUESTION pozisyonlarını bul - : olsa da olmasa da
        question_positions = []
        for m in re.finditer(r'\bQUESTION\s*:?\s*', response_text, re.IGNORECASE):
            question_positions.append(m.start())

        for i, pos in enumerate(question_positions):
            # Bir sonraki QUESTION'a kadar olan bloğu al
            end_pos = question_positions[i + 1] if i + 1 < len(question_positions) else len(response_text)
            block = response_text[pos:end_pos]

            # Bu bloktan QUESTION, ANALYSIS, ANSWER çıkar - ultra esnek
            q_match = re.search(r'QUESTION\s*:?\s*(.*?)(?=\s*ANALYSIS\s*:?|\s*$)', block, re.DOTALL | re.IGNORECASE)
            a_match = re.search(r'ANALYSIS\s*:?\s*(.*?)(?=\s*ANSWER\s*:?|\s*$)', block, re.DOTALL | re.IGNORECASE)
            ans_match = re.search(r'ANSWER\s*:?\s*(.*?)$', block, re.DOTALL | re.IGNORECASE)

            if q_match and a_match and ans_match:
                all_entries.append((
                    q_match.group(1).strip(),
                    a_match.group(1).strip(),
                    ans_match.group(1).strip()
                ))

    # APPROACH 3: Son çare - tüm metni satır satır tara ve pattern bul
    if len(all_entries) == 0:
        # Tüm metni bir regex ile tara - : opsiyonel
        mega_pattern = re.compile(
            r'QUESTION\s*:?\s*(.*?)\s*' +
            r'ANALYSIS\s*:?\s*(.*?)\s*' +
            r'ANSWER\s*:?\s*(.*?)' +
            r'(?=QUESTION\s*:?|===ENTRY|$)',
            re.DOTALL | re.IGNORECASE
        )
        all_entries = mega_pattern.findall(response_text)

    # Temizlik ve validation
    clean_entries = []
    for match in all_entries:
        if len(match) >= 3:
            question = match[0].strip()
            analysis = match[1].strip()
            answer = match[2].strip()

            # Başlık artıklarını temizle - daha agresif
            question = re.sub(r'^(question|soru)\s*:?\s*', '', question, flags=re.IGNORECASE).strip()
            analysis = re.sub(r'^(analysis|analiz)\s*:?\s*', '', analysis, flags=re.IGNORECASE).strip()
            answer = re.sub(r'^(answer|assistantfinal|cevap)\s*:?\s*', '', answer, flags=re.IGNORECASE).strip()

            # Delimiter artıklarını temizle
            answer = re.sub(r'===ENTRY_(END|START)===.*$', '', answer, flags=re.IGNORECASE | re.DOTALL).strip()
            question = re.sub(r'===ENTRY_(END|START)===.*$', '', question, flags=re.IGNORECASE | re.DOTALL).strip()
            analysis = re.sub(r'===ENTRY_(END|START)===.*$', '', analysis, flags=re.IGNORECASE | re.DOTALL).strip()

            # Sonraki entry başlıklarını temizle (answer'dan)
            answer = re.sub(r'\n\s*(QUESTION|ANALYSIS)\s*:?.*$', '', answer, flags=re.IGNORECASE | re.DOTALL).strip()

            # Çok toleranslı minimum uzunluk - doğal varyasyona izin ver
            # Sadece çok kısa/boş olanları filtrele
            if len(question) > 5 and len(analysis) > 15 and len(answer) > 30:
                clean_entries.append({
                    "question": question,
                    "analysis": analysis,
                    "answer": answer
                })

    return clean_entries

def format_training_entry(question, analysis, answer):
    """Tek bir veriyi training formatına dönüştür"""
    system_prompt = CONFIG["system_prompt"]

    text = f"<start_of_turn>system\\n{system_prompt}<end_of_turn>\\n"
    text += f"<start_of_turn>user\\n{question}<end_of_turn>\\n"
    text += f"<start_of_turn>model\\nanalysis\\n{analysis}\\nassistantfinal\\n{answer}\\n<end_of_turn>"

    return {"text": text}

def call_api(model_info, prompt):
    """API çağrısı yap (OpenRouter veya Gemini)"""
    if model_info["type"] == "openrouter":
        # OpenRouter API çağrısı
        headers = {
            "Authorization": f"Bearer {model_info['api_key']}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/yourusername/turkey-data-gen",
            "X-Title": "Turkey Data Generator"
        }

        data = {
            "model": CONFIG["openrouter_model"],
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": CONFIG["temperature"],
            "max_tokens": 32000  # Increased to avoid truncation
        }

        try:
            response = requests.post(
                CONFIG["openrouter_url"],
                headers=headers,
                json=data,
                timeout=300  # 5 minutes for high-weight categories
            )

            response.raise_for_status()

            # Debug: print raw response if it fails
            try:
                result = response.json()
            except json.JSONDecodeError as e:
                print(f"   ⚠️ JSON Parse Error. Raw response (first 500 chars):")
                print(f"   {response.text[:500]}")
                raise e

            # Check for API errors
            if "error" in result:
                raise ValueError(f"API Error: {result['error']}")

            return result["choices"][0]["message"]["content"]

        except requests.exceptions.RequestException as e:
            print(f"   ⚠️ Request Error: {e}")
            raise

    else:
        # Gemini API çağrısı
        response = model_info["model"].generate_content(prompt)
        return response.text

def generate_batch_for_category(model_info, category, num_entries):
    """Bir kategori için belirtilen sayıda veri üret (1 API çağrısı)"""
    max_retries = 3
    retry_count = 0

    while retry_count < max_retries:
        try:
            print(f"   📡 {num_entries} veri için API çağrısı yapılıyor...")

            # Prompt oluştur
            prompt = create_batch_prompt(category, num_entries)

            # API çağrısı yap
            response_text = call_api(model_info, prompt)

            if not response_text:
                raise ValueError("Boş yanıt alındı")

            # Parse et
            parsed_entries = parse_batch_response(response_text)

            # Debug: Eksik entry durumunda kaç tane QUESTION başlığı var kontrol et
            if len(parsed_entries) < num_entries:
                question_count = len(re.findall(r'\bQUESTION\s*:?\s*', response_text, re.IGNORECASE))
                entry_start_count = response_text.count('===ENTRY_START===')
                print(f"   🔍 Debug: Response'ta {question_count} QUESTION, {entry_start_count} ENTRY_START bulundu")

                # Raw response'u dosyaya kaydet
                debug_filename = f"debug_response_{category.replace('/', '_').replace(' ', '_')[:50]}_{num_entries}_{len(parsed_entries)}.txt"
                with open(debug_filename, "w", encoding="utf-8") as f:
                    f.write(f"Kategori: {category}\n")
                    f.write(f"İstenen: {num_entries}, Parse edilen: {len(parsed_entries)}\n")
                    f.write(f"QUESTION sayısı: {question_count}, ENTRY_START sayısı: {entry_start_count}\n")
                    f.write("="*80 + "\n\n")
                    f.write(response_text)
                print(f"   💾 Raw response kaydedildi: {debug_filename}")

                if question_count < num_entries:
                    print(f"   ⚠️ LLM sadece {question_count}/{num_entries} entry üretti (parsing problemi değil!)")

            # %80 veya üzeri kabul ediyoruz (20% hata toleransı)
            min_required = max(int(num_entries * 0.8), 1)
            if len(parsed_entries) < min_required:
                raise ValueError(f"Yetersiz veri parse edildi: {len(parsed_entries)}/{num_entries} - En az {min_required} adet gerekli!")

            # Başarı durumunu göster
            if len(parsed_entries) >= num_entries:
                print(f"   ✅ {len(parsed_entries)} veri parse edildi (hedef: {num_entries}) ✓✓")
            else:
                print(f"   ✅ {len(parsed_entries)} veri parse edildi (hedef: {num_entries}, %{int(100*len(parsed_entries)/num_entries)} başarı)")

            # Training formatına dönüştür
            formatted_entries = []
            for entry in parsed_entries:
                formatted = format_training_entry(
                    entry["question"],
                    entry["analysis"],
                    entry["answer"]
                )
                formatted_entries.append(formatted)

            return formatted_entries

        except Exception as e:
            retry_count += 1
            print(f"   ⚠️ Hata (Deneme {retry_count}/{max_retries}): {e}")

            if retry_count < max_retries:
                wait_time = 3 ** retry_count  # 3, 9, 27 saniye
                print(f"   ⏳ {wait_time} saniye bekleniyor...")
                time.sleep(wait_time)
            else:
                print(f"   ❌ {category} için veri üretilemedi")
                return []

    return []

def process_batch_parallel(models, batch_categories):
    """Paralel olarak batch kategorileri işle"""
    import concurrent.futures

    results = []
    failed = []

    def process_single(model, category, weight, idx):
        """Tek kategoriyi işle"""
        try:
            print(f"  [{idx}] 🔄 {category} (Ağırlık: {weight})")
            entries = generate_batch_for_category(model, category, weight)
            if entries:
                print(f"  [{idx}] ✅ {category}: {len(entries)} veri üretildi")
                return (category, entries, True)
            else:
                print(f"  [{idx}] ❌ {category}: Başarısız")
                return (category, [], False)
        except Exception as e:
            print(f"  [{idx}] ❌ {category}: Hata - {e}")
            return (category, [], False)

    # ThreadPoolExecutor ile paralel işle
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(models)) as executor:
        futures = []
        for idx, ((category, weight), model) in enumerate(zip(batch_categories, models), 1):
            future = executor.submit(process_single, model, category, weight, idx)
            futures.append(future)

        # Sonuçları topla
        for future in concurrent.futures.as_completed(futures):
            category, entries, success = future.result()
            if success and entries:
                results.append((category, entries))
            else:
                failed.append(category)

    return results, failed

def main():
    """Ana program"""
    # İstatistikleri göster
    total_categories = len(turkey_categories)
    total_data_points = sum([cat[1] for cat in turkey_categories])
    weights = [cat[1] for cat in turkey_categories]

    print(f"\n{'='*60}")
    print(f"📊 VERİ SETİ İSTATİSTİKLERİ")
    print(f"{'='*60}")
    print(f"Toplam kategori sayısı: {total_categories}")
    print(f"Toplam oluşturulacak veri: {total_data_points}")
    print(f"\nAğırlık dağılımı:")
    weight_dist = Counter(weights)
    for weight in sorted(weight_dist.keys(), reverse=True):
        print(f"  {weight:2d} veri: {weight_dist[weight]} kategori")
    print(f"{'='*60}\n")

    print("=" * 80)
    print("🇹🇷 TÜRKİYE SENTETİK VERİ ÜRETİCİSİ (WEIGHTED + PARALLEL) 🇹🇷")
    print("=" * 80)

    # Model bilgisini göster
    if USE_OPENROUTER:
        print(f"Model: {CONFIG['openrouter_model']} (OpenRouter)")
    else:
        print(f"Model: {CONFIG['gemini_model']} (Gemini)")

    print(f"Toplam Kategori: {len(turkey_categories)}")
    print(f"Hedef Toplam Veri: {total_data_points}")
    print("=" * 80)

    # API key'leri yükle
    print(f"\n🔧 API key'ler yükleniyor ({'OpenRouter' if USE_OPENROUTER else 'Gemini'})...")
    api_keys = load_api_keys()

    # Her API key için model oluştur
    models = [setup_model(key) for key in api_keys]
    print(f"✅ {len(models)} model hazır (Paralel işlem: {len(models)}x hızlı!)")

    # İlerleme ve veri setini yükle
    progress = load_progress()
    dataset = load_existing_dataset()

    print(f"\n📊 Mevcut durum:")
    print(f"   - Üretilmiş veri: {len(dataset)}")
    print(f"   - İşlenmiş kategori: {len(progress['completed_categories'])}/{len(turkey_categories)}")

    # İşlenecek kategorileri filtrele
    remaining_categories = [
        (cat, weight) for cat, weight in turkey_categories
        if cat not in progress["completed_categories"]
    ]

    if not remaining_categories:
        print("\n✅ Tüm kategoriler zaten işlenmiş!")
        return

    print(f"   - Kalan kategori: {len(remaining_categories)}")
    print(f"\n⏯️  Batch işleme başlıyor ({len(models)} paralel)...\n")

    # Batch'lere böl
    batch_size = len(models)
    total_batches = (len(remaining_categories) + batch_size - 1) // batch_size

    try:
        for batch_idx in range(0, len(remaining_categories), batch_size):
            batch_categories = remaining_categories[batch_idx:batch_idx + batch_size]
            current_batch_num = (batch_idx // batch_size) + 1

            print(f"\n{'='*80}")
            print(f"📦 BATCH {current_batch_num}/{total_batches} - {len(batch_categories)} kategori paralel işleniyor...")
            print(f"🕐 Başlangıç: {datetime.now().strftime('%H:%M')}")
            print(f"{'='*80}")

            # Batch başlangıç zamanı
            batch_start_time = time.time()

            # Paralel işle
            success_results, failed_categories = process_batch_parallel(models, batch_categories)

            # Batch bitiş zamanı
            batch_duration = time.time() - batch_start_time

            # Sadece başarılı olanları kaydet
            if success_results:
                print(f"\n💾 Batch {current_batch_num} başarılı sonuçları kaydediliyor...")

                for category, entries in success_results:
                    dataset.extend(entries)
                    progress["completed_categories"].append(category)
                    progress["total_generated"] = len(dataset)

                # Kaydet
                save_dataset(dataset)
                save_progress(progress)

                print(f"   ✅ {len(success_results)}/{len(batch_categories)} kategori kaydedildi")
                print(f"   📊 Toplam veri: {len(dataset)}")

            if failed_categories:
                print(f"   ⚠️ Başarısız: {len(failed_categories)} kategori atlandı")

            # Batch tamamlandı - süre bilgisi
            print(f"🕐 Bitiş: {datetime.now().strftime('%H:%M')} (Süre: {batch_duration:.1f}s)")

            # Batch arası kısa bekleme
            if current_batch_num < total_batches:
                print(f"\n⏳ Sonraki batch için 3 saniye bekleniyor...")
                time.sleep(3)

    except KeyboardInterrupt:
        print("\n\n⚠️ İşlem kullanıcı tarafından durduruldu!")

    finally:
        # Son durumu kaydet
        print("\n💾 Son durum kaydediliyor...")
        save_dataset(dataset)
        save_progress(progress)

        print("\n" + "=" * 80)
        print("✅ İŞLEM TAMAMLANDI!")
        print("=" * 80)
        print(f"📊 Toplam üretilen veri: {len(dataset)}")
        print(f"📊 Hedef veri sayısı: {total_data_points}")
        print(f"📊 İşlenen kategori: {len(progress['completed_categories'])}/{len(turkey_categories)}")
        print(f"📁 Veri seti dosyası: {CONFIG['output_file']}")
        print(f"📁 İlerleme dosyası: {CONFIG['progress_file']}")
        print("=" * 80)

if __name__ == "__main__":
    main()
