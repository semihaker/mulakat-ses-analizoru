"""Canlı Ses ve Mülakat Analizörü - Ana Uygulama Orkestratörü.

Tüm bileşenleri (yakalama, analiz, görselleştirme) koordine eden
ana uygulama sınıfını içerir.
"""

import io
import sys

# UTF-8 çıktı desteği (Windows için)
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import threading
from queue import Queue

from src.utils.logger import setup_logger
from src.capture.microphone import MicrophoneCapture
from src.capture.stream_manager import StreamManager
from src.core.processor import Islemci
from src.visualization.matplotlib_viz import Gorsellestirici
from src.config import THREAD_DURMA_SURE

logger = setup_logger(__name__)


class SesAnalizUygulamasi:
    """Ana uygulama: ses yakalama, analiz ve görselleştirmeyi koordine eder.

    Mimari:
    - Yakalama Thread: sounddevice callback ile mikrofonu okur → yakalama kuyruğu
    - Analiz Thread: yakalama kuyruğunu tüketir → dB/konuşma hızı analizi → analiz kuyruğu
    - Ana Thread: matplotlib görselleştirmesini çalıştırır (pencere kapanana kadar bloklar)

    Sabit threading modeli: Görselleştirme ana thread'de çalışır (GUI donmasını önler).
    """

    def __init__(self, device_id: int = None):
        """Uygulamayı başlat.

        Args:
            device_id: Ses cihazı ID'si (None = otomatik algılama)
        """
        logger.info("=" * 70)
        logger.info("Canlı Ses ve Mülakat Analizörü - Başlatılıyor")
        logger.info("=" * 70)

        # Thread'ler arası iletişim kuyrukları
        self.capture_queue = Queue(maxsize=10)
        self.analysis_queue = Queue(maxsize=20)

        # Bileşenler
        self.microphone = MicrophoneCapture(device=device_id)
        self.processor = Islemci(self.capture_queue, self.analysis_queue)
        self.visualizer = Gorsellestirici(self.analysis_queue)

        self.device_id = device_id
        self._running = False

        logger.info("Uygulama başlatma tamamlandı")

    def start(self) -> None:
        """Tüm uygulama bileşenlerini başlat ve görselleştirmeyi çalıştır."""
        if self._running:
            logger.warning("Uygulama zaten çalışıyor")
            return

        self._running = True

        try:
            # Cihaz bilgisini göster
            logger.info("\nSes cihazları taranıyor...")
            MicrophoneCapture.list_devices()

            # İşlemciyi başlat (arka plan thread'inde çalışır)
            logger.info("\n🔄 Ses işlemcisi başlatılıyor...")
            self.processor.baslat()
            logger.info("✓ İşlemci hazır")

            # Mikrofon yakalamayı başlat (callback tabanlı, bloklamaz)
            logger.info("🎙️  Mikrofon başlatılıyor...")
            self.microphone.start(callback=self._on_audio_chunk)
            logger.info("✓ Mikrofon hazır")

            logger.info("\n" + "=" * 70)
            logger.info("✅ Tüm bileşenler başlatıldı")
            logger.info("   • Mikrofon yakalama aktif")
            logger.info("   • Ses analizi çalışıyor")
            logger.info("   • Görselleştirme başlatılıyor (ana thread)")
            logger.info("=" * 70 + "\n")

            # Görselleştirmeyi ana thread'de çalıştır (pencere kapanana kadar bloklar)
            logger.info("🖼️  Görselleştirme penceresi açılıyor...")
            self.visualizer.baslat()  # plt.show() ile bloklar

        except KeyboardInterrupt:
            # Kullanıcı Ctrl+C yaptı, kapanışı finally bloğuna devret
            pass
        except Exception as e:
            logger.error(f"❌ Başlatma sırasında kritik hata: {e}", exc_info=True)
            self.shutdown()
            raise
        finally:
            # Temiz kapatma
            if self._running:
                self.shutdown()

    def _on_audio_chunk(self, chunk) -> None:
        """Mikrofon ses parçası callback'i.

        Args:
            chunk: Mikrofondan gelen ses örnekleri (normalize edilmiş)
        """
        # Bloklamayan put - kuyruk doluysa çerçeveyi atla
        try:
            self.capture_queue.put(chunk, block=False)
        except Exception:
            # Kuyruk dolu, bu çerçeveyi atla
            pass

    def shutdown(self) -> None:
        """Tüm bileşenleri düzgünce kapat."""
        if getattr(self, '_shutdown_started', False):
            return
        self._shutdown_started = True
        self._running = False
        
        print("\n--- KAPANIS SURECI BASLADI ---")

        # 1. Mikrofonu durdur
        try:
            self.microphone.stop()
        except Exception:
            pass

        # İlk grafik penceresini kapat
        try:
            import matplotlib.pyplot as plt
            plt.close('all')
        except Exception:
            pass
            
        print("1. İlk grafik penceresi kapatıldı. AI raporu bekleniyor...")

        # 2. İşlemciyi durdur (AI raporunu bekler)
        logs, ai_report = None, None
        try:
            if hasattr(self, 'processor'):
                result = self.processor.durdur(timeout=3.0)
                if result:
                    logs, ai_report = result
        except Exception:
            pass
            
        try:
            if hasattr(self, 'visualizer'):
                self.visualizer.durdur()
        except Exception:
            pass

        print("2. Ollama'dan yanıt alındı! Karne penceresi hazırlanıyor...")
        
        if logs and ai_report:
            try:
                from src.visualization.summary_viz import show_final_summary_dashboard
                show_final_summary_dashboard(logs, ai_report)
            except KeyboardInterrupt:
                pass
            except Exception as e:
                print(f"Dashboard gösterilemedi: {e}")

        print("--- KAPANIS SURECI TAMAMLANDI ---")

    def is_running(self) -> bool:
        """Uygulamanın çalışıp çalışmadığını kontrol et."""
        return self._running

    def __enter__(self):
        """Context manager girişi."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager çıkışı."""
        self.shutdown()


# Geriye uyumluluk alias'ı
AudioAnalyzerApp = SesAnalizUygulamasi


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Canlı Ses ve Mülakat Analizörü 🎤",
    )
    parser.add_argument(
        "--fly", "--easter-egg",
        action="store_true",
        dest="easter_egg",
        help="🐍 Python'un gizli süper gücünü keşfet!",
    )
    args = parser.parse_args()

    # ── Antigravity Easter Egg ──
    if args.easter_egg:
        logger.info("🚀 Antigravity modu etkinleştirildi – uçuyoruz!")
        import antigravity  # noqa: F401  (xkcd.com/353 açılır)

    app = SesAnalizUygulamasi()
    app.start()

