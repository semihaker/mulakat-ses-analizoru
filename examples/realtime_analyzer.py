"""Gerçek zamanlı ses analizörü ana giriş noktası."""

import sys
from pathlib import Path

# Proje kökünü path'e ekle
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.app import SesAnalizUygulamasi
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def main():
    """Ses analizörü uygulamasını çalıştır."""
    try:
        logger.info("\n" + "🎤 " * 35)
        logger.info("CANLI SES VE MÜLAKAT ANALİZÖRÜ v1.0")
        logger.info("🎤 " * 35 + "\n")

        # Uygulamayı oluştur ve çalıştır
        app = SesAnalizUygulamasi(device_id=None)  # Otomatik cihaz algılama

        # Görselleştirme penceresi kapanana kadar bloklar
        app.start()

    except KeyboardInterrupt:
        logger.info("\n\n⏹️  Uygulama kullanıcı tarafından sonlandırıldı")
        sys.exit(0)

    except Exception as e:
        logger.error(f"\n❌ Kritik hata: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
