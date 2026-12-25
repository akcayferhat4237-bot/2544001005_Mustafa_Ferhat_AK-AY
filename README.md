# 2544001005_Mustafa_Ferhat_AKÇAY

# Dinamik Fiyatlandırma & Müşteri Kaybı (Churn) Optimizasyon Terminali

Lojistik regresyon tabanlı müşteri kaybı (`churn`) tahminini kısıtlı kâr maksimizasyonu, Pareto analizi ve duyarlılık ısı haritasıyla birleştiren Python masaüstü karar destek uygulaması.

## Öne Çıkan Özellikler
- **Matematiksel Modelleme:** Fiyat, kıdem ve bağlılık değişkenlerine dayalı churn olasılığı ve beklenen net kâr optimizasyonu ($E[\Pi(P)] = (1 - P(\text{Churn}\mid P)) \cdot (P - C)$).
- **İnteraktif Masaüstü Arayüzü (`CustomTkinter`):** Birim maliyet, fiyat esnekliği çarpanı, maksimum churn kısıtı ve fiyat bandı için canlı sürgüler ve KPI kartları.
- **Bilgi ve Rehber Sistemi (`?`):** Her parametrenin ne işe yaradığını ve artırıp/azaltma etkilerini gösteren bilgi pencereleri ile grafik sekmelerinde açıklayıcı rehber satırı.
- **Görsel Analiz Sekmeleri:** Kâr–Churn eğrisi ($P^*$ işaretlemeli), Pareto sınırı (kâr vs. elde tutma) ve duyarlılık ısı haritası.
- **Baseline Karşılaştırması:** Mevcut ortalama fiyat senaryosuna göre yüzdesel kâr farkı ve kısıt ihlali uyarısı.

## Proje Yapısı
```text
MNÖ_ÖDEV/
├── app.py              # CustomTkinter masaüstü arayüzü ve Matplotlib panelleri
├── data_gen.py         # Sentetik abonelik ve fiyat esnekliği veri üreticisi
├── model.py            # Lojistik churn modeli, kısıtlı optimizasyon ve duyarlılık matrisi
├── requirements.txt    # Python bağımlılıkları
└── README.md           # Proje dokümantasyonu
```

## Kurulum ve Çalıştırma

### 1. Kaynak Koddan Çalıştırma
```bash
git clone <GITHUB_REPO_LINKIN>
cd <KLASOR_ADI>
pip install -r requirements.txt
python app.py
```

### 2. Hazır Masaüstü Paketi (`.exe`)
Kurulum gerektirmeden çalıştırmak için GitHub **Releases** bölümündeki `Fiyatlama_Terminali.exe` dosyasına çift tıklayabilirsiniz. İmzalanmamış PyInstaller derlemesi olduğu için Windows SmartScreen uyarısı çıkarsa *Daha fazla bilgi → Yine de çalıştır* seçilebilir.

## Teslim İçeriği
- Çalışır masaüstü uygulaması (`.exe` Release + kaynak kod)
- Detaylı proje raporu
- Proje sunum dosyası
- Kaynak kodlar ve `README.md`

## Notlar ve Kısıtlar
- Varsayılan akış tekrarlanabilirlik için sentetik veri üretir; gerçek kurum verilerine uyarlandığında doğrulama ve segment bazlı modelleme eklenmelidir.
- Hazırlayan: Mustafa Ferhat Akçay — Manisa Celal Bayar Üniversitesi, Veri Bilimi ve Analitiği

