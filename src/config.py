"""Canlı Ses ve Mülakat Analizörü - Genel Ayarlar"""

import os
from pathlib import Path

# Proje Bilgileri
PROJE_ADI = "Canlı Ses ve Mülakat Analizörü"
SURUM = "1.0.0"
PROJE_KOKU = Path(__file__).parent.parent

# Ses Yakalama Parametreleri
ORNEKLEME_HIZI = 16000  # Hz
BLOK_BOYUTU = 2048      # örnek
KANAL_SAYISI = 1        # mono

# Ses İşleme Parametreleri
DALGA_PENCERE_MS = 500  # ms
DALGA_PENCERE_ORNEK = int(ORNEKLEME_HIZI * DALGA_PENCERE_MS / 1000)

# Analiz Eşikleri
DB_UYARI_ESIGI = 70     # dB
RMS_EPSILON = 1e-10     # log(0) önleme
REFERANS_BASINC_PA = 20e-6  # 20 mikroPascal

# Konuşma Hızı Analizi
KONUSMA_PENCERE_MS = 500
MIN_HECE_ARALIGI_MS = 50
KONUSMA_HIZI_GECMISI = 6

# Gerçek Zamanlı Görselleştirme
GUNCELLEME_ARALIGI_MS = 66   # ~15 FPS
DB_GECMIS_UZUNLUK = 30
KONUSMA_HIZI_GOSTERIM = 30

# Kuyruk Parametreleri
SES_KUYRUK_MAX = 5
ANALIZ_KUYRUK_MAX = 10

# Matplotlib Ayarları
FIGURE_DPI = 100
FIGURE_BOYUT = (16, 10)
PLOT_STILI = "dark_background"

# Renkler
RENK_DALGA = "#00FF00"
RENK_DB_NORMAL = "#1E90FF"
RENK_DB_UYARI = "#FF0000"
RENK_UYARI_ARKA = "#8B0000"
RENK_UYARI_METIN = "#FFFF00"
RENK_KONUSMA_HIZI = "#00FFFF"

# Log Ayarları
LOG_SEVIYE = "INFO"
LOG_FORMAT = "[%(asctime)s] %(levelname)s - %(name)s: %(message)s"
LOG_DOSYA = PROJE_KOKU / "logs" / "analiz_logu.log"
LOG_DOSYA.parent.mkdir(parents=True, exist_ok=True)

# Thread Ayarları
THREAD_DAEMON = False
THREAD_DURMA_SURE = 5

# Özellikler
UYARI_SESI_AKTIF = False
DOSYAYA_LOG = True
KONSOLA_LOG = True

# Geliştirici Modu
GELISTIRICI_MODU = False
CIHAZ_BILGISI_YAZDIR = True
