"""Canlı Ses ve Mülakat Analizörü - Profesyonel Gerçek Zamanlı Dashboard.

2×2 grid yerleşimi ile üst satır birleştirilmiş dalga formu,
alt sol dB trendi (entegre dijital gösterge + dinamik uyarı),
alt sağ konuşma hızı trendi (entegre dijital gösterge).

Tüm özet/metin panelleri kaldırılmış; bilgiler doğrudan grafik
içi ax.text() göstergeleriyle sunulmaktadır.
"""

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.gridspec import GridSpec
from queue import Queue, Empty

from src.utils.logger import setup_logger
from src.utils.ring_buffer import RingBuffer
from src.visualization.plot_config import configure_matplotlib
from src.config import (
    DALGA_PENCERE_ORNEK,
    GUNCELLEME_ARALIGI_MS,
    DB_GECMIS_UZUNLUK,
    ORNEKLEME_HIZI,
    DB_UYARI_ESIGI,
    RENK_DALGA,
    RENK_DB_NORMAL,
    RENK_DB_UYARI,
    RENK_KONUSMA_HIZI,
)

logger = setup_logger(__name__)
matplotlib.use("TkAgg")

# ── Tema Sabitleri ──────────────────────────────────────────────────────
_ARKA_PLAN_NORMAL = "#0a0a0a"          # Panel varsayılan arka planı
_ARKA_PLAN_UYARI  = "#8B0000"          # dB paneli uyarı arka planı (darkred)
_GOSTERGE_RENK    = "#00FFFF"          # Dijital gösterge yazı rengi (cyan)
_GOSTERGE_BOYUT   = 20                 # Gösterge punto büyüklüğü
_PENCERE_BOYUT    = (16, 9)            # Daha kompakt, 16:9 oran
_FIG_DPI          = 100


class Gorsellestirici:
    """Profesyonel canlı dashboard: 2×2 grid, entegre göstergeler, dinamik uyarı.

    Yerleşim:
        ┌──────────────────────────────────────┐
        │        Anlık Ses Dalgası (colspan=2)  │
        ├──────────────────┬───────────────────┤
        │  Ses Şiddeti dB  │ Konuşma Hızı Hz/s │
        └──────────────────┴───────────────────┘

    Her alt panelin iç üst-ortasında anlık değeri gösteren büyük dijital
    gösterge bulunur. dB paneli 70 dB aşıldığında arka planını darkred
    yapar ve gösterge metnini "🚨 YÜKSEK ENERJİ!" olarak değiştirir.
    """

    # ────────────────────────── YAŞAM DÖNGÜSÜ ──────────────────────────

    def __init__(self, analiz_kuyrugu: Queue):
        """Görselleştiriciyi yapılandır.

        Args:
            analiz_kuyrugu: İşlemciden analiz sonuçları alan kuyruk.
        """
        self.analiz_kuyrugu = analiz_kuyrugu

        # Veri tamponları
        self.dalga_buffer = RingBuffer(DALGA_PENCERE_ORNEK)
        self.db_gecmis: list[float] = []
        self.konusma_gecmis: list[float] = []

        # Anlık değerler
        self._db: float = 0.0
        self._konusma: float = 0.0
        self._uyari: bool = False

        # Durum
        self._calisiyor: bool = False

        # Matplotlib nesneleri (baslat() içinde oluşturulur)
        self.fig = None
        self.ax_dalga = None
        self.ax_db = None
        self.ax_konusma = None
        self.line_dalga = None
        self.line_db = None
        self.line_konusma = None

        # Dijital gösterge Text nesneleri
        self._gauge_db = None
        self._gauge_konusma = None

        logger.info("Gorsellestirici baslatildi")

    # ───────────────────────── PANEL OLUŞTURMA ─────────────────────────

    def _grafik_olustur(self) -> None:
        """2×2 grid yerleşimini ve tüm grafik elemanlarını oluşturur."""
        configure_matplotlib()
        plt.style.use('dark_background')

        self.fig = plt.figure(figsize=_PENCERE_BOYUT, dpi=_FIG_DPI)
        self.fig.patch.set_facecolor("#1a1a1a")

        # Başlık
        self.fig.suptitle(
            "[ CANLI SES VE MULAKAT ANALIZI ]",
            fontsize=18,
            fontweight="bold",
            color="white",
            y=0.97,
        )

        # 2 satır × 2 sütun grid; üst satır birleşik (colspan)
        gs = GridSpec(
            2, 2,
            figure=self.fig,
            hspace=0.35,
            wspace=0.30,
            top=0.91,
            bottom=0.06,
            left=0.07,
            right=0.97,
        )

        # ── Üst satır: Anlık Ses Dalgası (colspan=2) ──
        self.ax_dalga = self.fig.add_subplot(gs[0, :])
        self._panel_dalga_ayarla()

        # ── Alt sol: Ses Şiddeti (dB) ──
        self.ax_db = self.fig.add_subplot(gs[1, 0])
        self._panel_db_ayarla()

        # ── Alt sağ: Konuşma Hızı (Hece/Sn) ──
        self.ax_konusma = self.fig.add_subplot(gs[1, 1])
        self._panel_konusma_ayarla()

    def _panel_dalga_ayarla(self) -> None:
        """Dalga formu panelini yapılandır."""
        ax = self.ax_dalga
        ax.set_title("Anlık Ses Dalgası", fontsize=13, fontweight="bold", pad=10)
        ax.set_ylabel("Genlik", fontsize=10)
        ax.set_ylim(-1.0, 1.0)
        ax.set_xlim(0, 0.5)
        ax.grid(True, alpha=0.15, linestyle="--")
        ax.set_facecolor(_ARKA_PLAN_NORMAL)
        (self.line_dalga,) = ax.plot(
            [], [], color=RENK_DALGA, linewidth=0.8, alpha=0.9,
        )

    def _panel_db_ayarla(self) -> None:
        """dB panelini yapılandır – eşik çizgisi + dijital gösterge."""
        ax = self.ax_db
        ax.set_title("Ses Şiddeti (dB)", fontsize=13, fontweight="bold", pad=10)
        ax.set_ylabel("dB", fontsize=10)
        ax.set_ylim(0, 100)
        ax.set_facecolor(_ARKA_PLAN_NORMAL)
        ax.grid(True, alpha=0.15, linestyle="--")

        # Uyarı eşik çizgisi
        ax.axhline(
            y=DB_UYARI_ESIGI,
            color=RENK_DB_UYARI,
            linestyle="--",
            linewidth=1.5,
            alpha=0.6,
            label=f"Eşik ({DB_UYARI_ESIGI} dB)",
        )
        ax.legend(loc="upper right", fontsize=8, framealpha=0.3)

        (self.line_db,) = ax.plot(
            [], [], color=RENK_DB_NORMAL, linewidth=2, marker="o", markersize=3,
        )

        # Dijital gösterge – panelin iç üst ortası
        self._gauge_db = ax.text(
            0.5, 0.92, "0.0 dB",
            transform=ax.transAxes,
            ha="center", va="top",
            fontsize=_GOSTERGE_BOYUT,
            fontweight="bold",
            color=_GOSTERGE_RENK,
            family="monospace",
            bbox=dict(
                facecolor="#000000", alpha=0.55,
                edgecolor=_GOSTERGE_RENK, linewidth=0.8,
                boxstyle="round,pad=0.3",
            ),
        )

    def _panel_konusma_ayarla(self) -> None:
        """Konuşma hızı panelini yapılandır + dijital gösterge."""
        ax = self.ax_konusma
        ax.set_title("Konuşma Hızı (Hece/Sn)", fontsize=13, fontweight="bold", pad=10)
        ax.set_ylabel("Hece/Sn", fontsize=10)
        ax.set_ylim(0, 10)
        ax.set_facecolor(_ARKA_PLAN_NORMAL)
        ax.grid(True, alpha=0.15, linestyle="--")

        (self.line_konusma,) = ax.plot(
            [], [], color=RENK_KONUSMA_HIZI, linewidth=2, marker="s", markersize=3,
        )

        # Dijital gösterge – panelin iç üst ortası
        self._gauge_konusma = ax.text(
            0.5, 0.92, "0.00 hz/s",
            transform=ax.transAxes,
            ha="center", va="top",
            fontsize=_GOSTERGE_BOYUT,
            fontweight="bold",
            color=_GOSTERGE_RENK,
            family="monospace",
            bbox=dict(
                facecolor="#000000", alpha=0.55,
                edgecolor=_GOSTERGE_RENK, linewidth=0.8,
                boxstyle="round,pad=0.3",
            ),
        )

    # ─────────────────────── ANİMASYON DÖNGÜSÜ ────────────────────────

    def baslat(self) -> None:
        """Görselleştirme penceresini aç ve animasyonu başlat.

        Bu metot ana thread'de çalışmalıdır. plt.show() ile bloklar
        ve pencere kapanana kadar geri dönmez.
        """
        if self._calisiyor:
            logger.warning("Görselleştirici zaten çalışıyor")
            return
        self._calisiyor = True

        self._grafik_olustur()

        # Animasyon
        self._anim = FuncAnimation(
            self.fig,
            self._guncelle,
            interval=GUNCELLEME_ARALIGI_MS,
            blit=False,
            repeat=True,
            cache_frame_data=False,
        )

        try:
            plt.show()
        except Exception as e:
            logger.error(f"Görselleştirme hatası: {e}")
        finally:
            self._calisiyor = False
            if self.fig is not None:
                plt.close(self.fig)
            logger.info("Görselleştirme penceresi kapandı")

    def _guncelle(self, frame) -> None:
        """Her animasyon frame'inde çağrılır – kuyruk oku, grafikleri güncelle.

        Args:
            frame: Animasyon çerçeve numarası (kullanılmaz).
        """
        # ── 1. Kuyruktan yeni verileri oku ──
        self._kuyruk_oku()

        # ── 2. Dalga formu çiz ──
        self._dalga_guncelle()

        # ── 3. dB trendi + dijital gösterge + uyarı ──
        self._db_guncelle()

        # ── 4. Konuşma hızı trendi + dijital gösterge ──
        self._konusma_guncelle()

    # ─────────────────────── VERİ OKUMA ────────────────────────────────

    def _kuyruk_oku(self) -> None:
        """Analiz kuyruğundan en fazla 5 sonuç tüketir."""
        islem = 0
        while not self.analiz_kuyrugu.empty() and islem < 5:
            try:
                sonuc = self.analiz_kuyrugu.get_nowait()
                if sonuc is None:
                    continue

                # Dalga formu
                dalga = sonuc.get("waveform")
                if dalga is not None and len(dalga) > 0:
                    self.dalga_buffer.extend(dalga)

                # dB ve konuşma hızı geçmişi
                db = sonuc.get("db", 0.0)
                konusma = sonuc.get("speech_rate", 0.0)

                self.db_gecmis.append(db)
                self.konusma_gecmis.append(konusma)

                # Sabit tampon boyutu
                if len(self.db_gecmis) > DB_GECMIS_UZUNLUK:
                    self.db_gecmis.pop(0)
                if len(self.konusma_gecmis) > DB_GECMIS_UZUNLUK:
                    self.konusma_gecmis.pop(0)

                self._db = db
                self._konusma = konusma
                self._uyari = sonuc.get("alert", False)
                islem += 1

            except Empty:
                break
            except Exception as e:
                logger.warning(f"Çerçeve işlenirken hata: {e}")

    # ─────────────────────── GRAFİK GÜNCELLEMELERİ ────────────────────

    def _dalga_guncelle(self) -> None:
        """Dalga formu çizgisini güncelle."""
        if not self.dalga_buffer.is_full():
            return
        dalga_veri = self.dalga_buffer.get_array()
        x_dalga = np.linspace(0, len(dalga_veri) / ORNEKLEME_HIZI, len(dalga_veri))
        self.line_dalga.set_data(x_dalga, dalga_veri)
        self.ax_dalga.set_xlim(0, max(0.3, len(dalga_veri) / ORNEKLEME_HIZI))

    def _db_guncelle(self) -> None:
        """dB trend çizgisini, dijital göstergeyi ve uyarı arka planını güncelle."""
        if len(self.db_gecmis) > 0:
            x_db = np.arange(len(self.db_gecmis))
            self.line_db.set_data(x_db, self.db_gecmis)
            self.line_db.set_color(RENK_DB_UYARI if self._uyari else RENK_DB_NORMAL)
            self.ax_db.set_xlim(-1, max(2, len(self.db_gecmis)))

        # ── Dinamik uyarı sistemi ──
        if self._uyari:
            # Eşik aşıldı → koyu kırmızı arka plan + uyarı metni
            self.ax_db.set_facecolor(_ARKA_PLAN_UYARI)
            self._gauge_db.set_text(f"🚨 YÜKSEK ENERJİ!  {self._db:.1f} dB")
            self._gauge_db.set_color("#FFFF00")
            bbox = self._gauge_db.get_bbox_patch()
            if bbox is not None:
                bbox.set_edgecolor("#FFFF00")
        else:
            # Normal durum
            self.ax_db.set_facecolor(_ARKA_PLAN_NORMAL)
            self._gauge_db.set_text(f"{self._db:.1f} dB")
            self._gauge_db.set_color(_GOSTERGE_RENK)
            bbox = self._gauge_db.get_bbox_patch()
            if bbox is not None:
                bbox.set_edgecolor(_GOSTERGE_RENK)

    def _konusma_guncelle(self) -> None:
        """Konuşma hızı trend çizgisini ve dijital göstergeyi güncelle."""
        if len(self.konusma_gecmis) > 0:
            x_kon = np.arange(len(self.konusma_gecmis))
            self.line_konusma.set_data(x_kon, self.konusma_gecmis)
            self.ax_konusma.set_xlim(-1, max(2, len(self.konusma_gecmis)))

        # Dijital gösterge
        self._gauge_konusma.set_text(f"{self._konusma:.2f} hece/sn")

    # ─────────────────────── KONTROL ───────────────────────────────────

    def calisiyor_mu(self) -> bool:
        """Görselleştiricinin çalışıp çalışmadığını kontrol et."""
        return self._calisiyor

    def durdur(self) -> None:
        """Görselleştirme penceresini kapat ve kaynakları serbest bırak."""
        if self._calisiyor:
            try:
                plt.close(self.fig)
            except Exception:
                pass
            self._calisiyor = False
            logger.info("Görselleştirici durduruldu")
