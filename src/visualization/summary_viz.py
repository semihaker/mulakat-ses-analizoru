import textwrap
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

def show_final_summary_dashboard(json_logs, ai_report_text):
    """Mülakat sonu özetini gösteren matplotlib dashboard'u."""
    if not json_logs:
        print("Gösterilecek log verisi yok.")
        return
        
    import matplotlib
    plt.switch_backend('TkAgg')
    plt.clf()
    plt.cla()
    
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(12, 6))
    fig.canvas.manager.set_window_title("Mülakat Sonucu - AI Değerlendirme")
    fig.patch.set_facecolor("#1a1a1a")
    
    gs = GridSpec(2, 2, figure=fig, width_ratios=[1, 1], height_ratios=[1, 1])
    
    # Sol taraf (Metin)
    ax_text = fig.add_subplot(gs[:, 0])
    ax_text.axis('off')
    
    # Metni sar (wrap) - textwrap ile satırları böleriz
    wrapped_text = "\n".join(textwrap.wrap(ai_report_text, width=80))
    
    ax_text.text(
        0.05, 0.95, 
        "OLLAMA YAPAY ZEKA RAPORU\n\n" + wrapped_text, 
        transform=ax_text.transAxes, 
        fontsize=11, 
        verticalalignment='top', 
        color='#00FFFF',
        family='sans-serif'
    )
    
    # Sağ taraf (Grafikler)
    dakikalar = [log["dakika"] for log in json_logs]
    db_degerleri = [log["ortalama_ses_dB"] for log in json_logs]
    hiz_degerleri = [log["konusma_hizi_hece_sn"] for log in json_logs]
    
    # Üst sağ: dB
    ax_db = fig.add_subplot(gs[0, 1])
    ax_db.plot(dakikalar, db_degerleri, marker='o', color='#FF4500', linewidth=2)
    ax_db.set_title("Ortalama Ses Şiddeti (dB)", color='white', fontsize=10)
    ax_db.set_ylabel("dB")
    ax_db.grid(True, alpha=0.2)
    if len(dakikalar) > 0:
        ax_db.set_xticks(dakikalar)
    
    # Alt sağ: Konuşma hızı
    ax_rate = fig.add_subplot(gs[1, 1])
    ax_rate.plot(dakikalar, hiz_degerleri, marker='s', color='#00FF00', linewidth=2)
    ax_rate.set_title("Konuşma Hızı (Hece/Sn)", color='white', fontsize=10)
    ax_rate.set_xlabel("Dakika")
    ax_rate.set_ylabel("Hece/Sn")
    ax_rate.grid(True, alpha=0.2)
    if len(dakikalar) > 0:
        ax_rate.set_xticks(dakikalar)
    
    plt.tight_layout()
    plt.show(block=True)
