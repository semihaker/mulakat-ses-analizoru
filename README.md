<img width="1593" height="925" alt="q" src="https://github.com/user-attachments/assets/10f4e2ff-b372-445b-9ec5-34fe55b6fcfb" />


# Mülakat Ses Analizörü

Mülakat Ses Analizörü, insan kaynakları değerlendirme süreçlerinde adayların mülakat sırasındaki ses dalgalanmalarını (dB) ve konuşma temposunu (hece/saniye) gerçek zamanlı olarak ölçümleyen, Psylabs davranışsal analiz standartlarına uygun olarak tasarlanmış bir psikometrik değerlendirme aracıdır.

Sistem, elde edilen verileri yerel bir Büyük Dil Modeli (Ollama destekli LLM) aracılığıyla analiz ederek adayın stres toleransı, özgüveni, kognitif yükü ve iletişim yetkinliği hakkında otomatik bir rapor oluşturmaktadır.

## Temel Özellikler

- Gerçek Zamanlı Davranışsal Analiz: Ses dalgalanmaları ve konuşma temposu (hece hızı) verilerinden anlık stres ve bilişsel yük tahmini.
- Yerel Yapay Zeka (Ollama) Entegrasyonu: Mülakat bitiminde toplanan veriler güvenli bir şekilde yerel dil modeline (örn: Llama 3) iletilir. Dışa veri aktarımı yapılmadığı için kurumsal veri güvenliği standartlarına tamamen uygundur.
- Yapılandırılmış İK Raporlaması: Dil modeli, doğrudan "Genel Değerlendirme" ve "Gelişim Tavsiyeleri" olmak üzere iki net bölümden oluşan, tamamen Türkçe ve amaca yönelik profesyonel çıktılar üretir.
- Kapsamlı Görsel Dashboard: Oturum sonlandırıldığında yapay zeka değerlendirme raporu ve mülakat süresince elde edilen parametre grafiklerinin bulunduğu nihai bir analiz ekranı (dashboard) sunulur. Geniş metin alanı ile okunaklı bir yapı sağlanmıştır.
- Güvenli Kapanış Döngüsü: Canlı arayüz terminal üzerinden (Ctrl+C) veya çarpı (X) butonundan kapatılsa dahi sistem çökmez; süreci güvenli şekilde durdurup AI değerlendirmesini bekleyerek nihai analiz penceresini açar.
- Dinamik Kriz Durumu Uyarısı: Mülakat anında ses şiddeti önceden belirlenen eşiği (örn: 70 dB) aştığında arayüz üzerinden görsel bir yüksek enerji uyarısı verilir.
- Asenkron Mimari: Ses yakalama, veri işleme ve görselleştirme süreçleri paralel iş parçacıklarında (thread) çalıştırılarak yüksek performans ve düşük gecikme sağlanır.

## Sistem Mimarisi

Sistem, aşağıdaki süreçleri sırasıyla takip etmektedir:

1. Mikrofon Girişi (Asenkron Ses Yakalama)
2. Veri İşleme (RMS ve Onset Algoritmaları)
3. Psylabs AI Değerlendirici Modülü (Dakika bazlı JSON loglama)
4. Matplotlib Canlı Görselleştirme (Canlı Takip)
5. Kapanış ve Log Derleme
6. Ollama LLM Raporlama ve Nihai Analiz Dashboard'unun Oluşturulması

## Kurulum ve Gereksinimler

Projenin tam kapasiteyle çalışabilmesi için sistemde Python bağımlılıklarına ek olarak Ollama servisinin kurulu olması gerekmektedir.

Gereksinimler:
- Python 3.10 veya üzeri
- Ses giriş donanımı (Mikrofon)
- Ollama (Yerel LLM servisi) ve Llama 3 (veya Phi-3 vb.) modeli

Kurulum Adımları:

```bash
# Proje dizinine geçiş
cd "Mülakat Ses Analizörü"

# Python bağımlılıklarının yüklenmesi
pip install -r requirements.txt

# Ollama modelinin hazırlanması (Sisteminizde yüklü değilse)
ollama pull llama3
```

Çalıştırma:

```bash
python -m src.app
```

## Analiz Kriterleri

Yapay Zeka Değerlendiricisi, mülakat verilerini şu temel parametreler üzerinden inceler:

1. Özgüven ve Kararlılık: Ses şiddetinin (dB) genel istikrarı ve konuşma temposunun olağan aralıkta (saniyede 2-4 hece) seyretmesi.
2. Stres ve Panik Yönetimi: Belirlenen uyarı eşiklerinin sık ihlal edilmesi ve konuşma hızının saniyede 5+ hece değerlerine çıkması panik veya savunmacı reaksiyon olarak loglanmaktadır.
3. Kognitif Yük (Bilişsel Zorlanma): Konuşma hızının saniyede 0-1 aralığına düşmesi ve ortalama sesin aşırı azalması, adayın soruları yanıtlarken yaşadığı zihinsel yükün ve uzun duraksamaların göstergesi olarak kabul edilir.

## Proje Dizini

```text
Mülakat Ses Analizörü/
├── src/
│   ├── config.py                # Kurumsal parametreler ve eşik değerleri
│   ├── app.py                   # Uygulama ana orkestratörü
│   ├── analysis/
│   │   ├── ai_evaluator.py      # LLM loglama ve analiz modülü
│   │   ├── intensity.py         # Ses şiddeti (RMS) analizi
│   │   └── speech_rate.py       # Konuşma hızı algoritmaları
│   ├── capture/
│   │   ├── microphone.py        # Mikrofon donanım entegrasyonu
│   │   └── stream_manager.py    # Kuyruk ve veri akış yönetimi
│   ├── core/
│   │   └── processor.py         # Asenkron veri işleme servisi
│   └── visualization/
│       ├── matplotlib_viz.py    # Gerçek zamanlı arayüz (Canlı Takip)
│       └── summary_viz.py       # Kapanış ve AI analiz dashboard'u
├── requirements.txt             # Python bağımlılıkları
└── README.md                    # Proje dokümantasyonu
```

## Kurumsal Kullanım Notu

Bu araç, mülakat kararlarında tek başına bir belirleyici olmamakla birlikte, insan kaynakları uzmanlarına adayın stres toleransı ve kriz yönetimi kapasitesi hakkında veri odaklı içgörüler sunmak amacıyla tasarlanmıştır. Veriler tamamen dışa kapalı bir ağda ve yerel sistemlerde işlenmektedir.
