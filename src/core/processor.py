"""Canlı Ses ve Mülakat Analizörü - Ses İşleme ve Analiz Pipeline'ı"""

import threading
import numpy as np
from typing import Optional
from queue import Queue, Empty

from src.utils.logger import setup_logger
from src.analysis.intensity import IntensityAnalyzer
from src.analysis.speech_rate import SpeechRateAnalyzer
from src.analysis.ai_evaluator import AIEvaluator
from src.config import DB_UYARI_ESIGI, THREAD_DAEMON, THREAD_DURMA_SURE

logger = setup_logger(__name__)


class Islemci:
    """Ses verisini işleyip analiz eden ana iş parçacığı (thread).

    Yakalama kuyruğundan ses verisini alır, dB ve konuşma hızı analizi yapar,
    sonuçları analiz kuyruğuna gönderir.
    """

    def __init__(self, yakalama_kuyrugu: Queue, analiz_kuyrugu: Queue):
        """İşlemciyi başlat.

        Args:
            yakalama_kuyrugu: Ses verisinin geldiği kuyruk
            analiz_kuyrugu: Analiz sonuçlarının gönderildiği kuyruk
        """
        self.yakalama_kuyrugu = yakalama_kuyrugu
        self.analiz_kuyrugu = analiz_kuyrugu
        self.intensity = IntensityAnalyzer(history_size=30)
        self.speech = SpeechRateAnalyzer(history_size=6)
        self.ai_evaluator = AIEvaluator()
        self._calisiyor = False
        self._thread: Optional[threading.Thread] = None
        self._durdur = threading.Event()
        self._alert = False
        self._islenen_parca = 0
        logger.info("Islemci baslatildi")

    def baslat(self) -> None:
        """İşleme thread'ini başlat."""
        if self._calisiyor:
            logger.warning("İşlemci zaten çalışıyor")
            return
        self._calisiyor = True
        self._durdur.clear()
        self._thread = threading.Thread(target=self._dongu, daemon=THREAD_DAEMON)
        self._thread.start()
        logger.info("✓ İşlemci başlatıldı")

    def durdur(self, timeout: float = THREAD_DURMA_SURE):
        """İşleme thread'ini durdur.

        Args:
            timeout: Thread'in durması için beklenecek süre (saniye)
        """
        if not self._calisiyor:
            return None, None
        logger.info("İşlemci durduruluyor...")
        self._durdur.set()
        if self._thread:
            self._thread.join(timeout=timeout)
        self._calisiyor = False
        logger.info("İşlemci durdu")
        
        # Mülakat sonu raporunu oluştur ve döndür
        return self.ai_evaluator.generate_final_report()

    def _dongu(self) -> None:
        """Ana ses işleme döngüsü — thread içinde çalışır."""
        logger.info("Ses işleme döngüsü başlatıldı")
        while not self._durdur.is_set():
            try:
                ses = self.yakalama_kuyrugu.get(timeout=0.2)
                if ses is None or len(ses) == 0:
                    continue

                # Analiz
                db = self.intensity.update(ses)
                konusma = self.speech.update(ses)

                # Sessizlikte konuşma hızı 0'a sabitlenir
                if db < 30.0:
                    konusma = 0.0

                self._alert = db > DB_UYARI_ESIGI
                self._islenen_parca += 1
                
                # AI Değerlendiricisine veri besle (dakikalık loglar için)
                self.ai_evaluator.add_data(db, konusma, self._alert)

                sonuc = {
                    "waveform": ses,
                    "db": db,
                    "db_ort": self.intensity.get_average_db(),
                    "db_max": self.intensity.get_max_db(),
                    "speech_rate": konusma,
                    "speech_rate_ort": self.speech.get_average_rate(),
                    "alert": self._alert,
                    "islenen_parca": self._islenen_parca,
                }

                # Görselleştirme kuyruğuna gönder (bloklamadan)
                try:
                    self.analiz_kuyrugu.put_nowait(sonuc)
                except Exception:
                    pass  # Kuyruk doluysa bu çerçeveyi atla

            except Empty:
                # Veri yok, devam et
                continue
            except Exception as e:
                logger.error(f"İşlemci döngüsünde hata: {e}")

        logger.info(f"Ses işleme döngüsü sona erdi. İşlenen parça: {self._islenen_parca}")

    def calisiyor_mu(self) -> bool:
        """İşlemcinin çalışıp çalışmadığını kontrol et."""
        return self._calisiyor

    def istatistikler(self) -> dict:
        """İşlemci istatistiklerini döndür."""
        return {
            "islenen_parca": self._islenen_parca,
            "alert_aktif": self._alert,
            "anlik_db": self.intensity.get_current_db(),
            "ortalama_db": self.intensity.get_average_db(),
            "anlik_konusma_hizi": self.speech.get_current_rate(),
        }

    def __enter__(self):
        """Context manager girişi."""
        self.baslat()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager çıkışı."""
        self.durdur()
