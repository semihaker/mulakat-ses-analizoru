import time
import json
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class AIEvaluator:
    """Psylabs standartlarında davranışsal analiz yapan,
    mülakat verilerini 1 dakikalık bloklar halinde loglayan modül.
    """
    def __init__(self):
        self.start_time = time.time()
        self.current_minute = 1
        self.logs = []
        
        # Anlık dakika tamponları
        self.db_values = []
        self.speech_rates = []
        self.panic_count = 0
        self.silence_count = 0
        self.total_frames = 0
        
        self.was_panic = False
        
    def add_data(self, db: float, speech_rate: float, is_panic: bool):
        current_time = time.time()
        elapsed = current_time - self.start_time
        
        self.db_values.append(db)
        self.speech_rates.append(speech_rate)
        
        # Sadece paniğe yeni geçildiğinde sayacı artır (debounce)
        if is_panic and not self.was_panic:
            self.panic_count += 1
        self.was_panic = is_panic
            
        # Sessizlik algılaması (dB düşük ve konuşma hızı 0'a yakınsa)
        if db < 40.0 and speech_rate < 0.5:
            self.silence_count += 1
            
        self.total_frames += 1
        
        # 1 dakika dolduysa logla
        if elapsed >= 60.0:
            self._log_minute()
            self.start_time = current_time
            self.current_minute += 1
            
    def _log_minute(self):
        if not self.db_values:
            return
            
        avg_db = sum(self.db_values) / len(self.db_values)
        max_db = max(self.db_values)
        avg_speech = sum(self.speech_rates) / len(self.speech_rates)
        
        silence_ratio = (self.silence_count / self.total_frames) * 100 if self.total_frames > 0 else 0
        
        log = {
            "dakika": self.current_minute,
            "ortalama_ses_dB": round(avg_db, 1),
            "maksimum_dB": round(max_db, 1),
            "konusma_hizi_hece_sn": round(avg_speech, 1),
            "sessizlik_orani": f"%{round(silence_ratio)}",
            "panik_uyarisi_sayisi_70dB": self.panic_count
        }
        self.logs.append(log)
        
        # Resetle
        self.db_values = []
        self.speech_rates = []
        self.panic_count = 0
        self.silence_count = 0
        self.total_frames = 0
        
    def generate_final_report(self):
        """Uygulama kapandığında logları Ollama'ya gönderir ve AI raporunu döndürür."""
        
        # Son dakika bitmediyse bile veriyi kaydet (örn: 3.5 dakika sürdü)
        if self.total_frames > 0:
            self._log_minute()
            
        if not self.logs:
            return None, "Yeterli veri toplanamadı."
            
        print("\n" + "="*70)
        print("🤖 Ollama Yapay Zeka Raporu Hazırlıyor, Lütfen Bekleyin...")
        print("="*70)
        
        messages = [
            {
                'role': 'system',
                'content': (
                    "Sen uzman bir İK psikometristisin. Sana verilen mülakat ses loglarını analiz et.\n"
                    "KESİN KURAL 1: Yanıtın istisnasız tamamen TÜRKÇE olmalıdır.\n"
                    "KESİN KURAL 2: Çok kısa, net ve vurucu olmalıdır. Uzun, karmaşık paragraflar yazma.\n"
                    "KESİN KURAL 3: Yanıt formatın sadece iki bölümden oluşsun: Önce 2-3 cümlelik 'Genel Değerlendirme', "
                    "ardından madde imleri (-) kullanarak 2 adet pratik 'Gelişim Tavsiyesi'."
                )
            },
            {
                'role': 'user',
                'content': json.dumps(self.logs, ensure_ascii=False)
            }
        ]
        
        try:
            # pyrefly: ignore [missing-import]
            import ollama
            # Model olarak 'llama3' istenmişti, ortamınızda phi3 varsa onu da kullanabilirsiniz.
            response = ollama.chat(model='llama3', messages=messages)
            ai_response = response['message']['content']
        except Exception as e:
            logger.error(f"Ollama API hatası: {e}")
            ai_response = "Yapay Zeka Raporu Alınamadı. Hata: " + str(e)
            
        return self.logs, ai_response
