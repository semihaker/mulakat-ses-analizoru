"""Matplotlib Türkçe Dashboard Ayarları"""

import matplotlib
import matplotlib.pyplot as plt

matplotlib.use("TkAgg")

from src.config import (
    PLOT_STILI,
    FIGURE_DPI,
    FIGURE_BOYUT,
)

plt.style.use(PLOT_STILI)

def configure_matplotlib():
    plt.rcParams.update({
        "figure.dpi": FIGURE_DPI,
        "figure.figsize": FIGURE_BOYUT,
        "figure.autolayout": False,
        "lines.linewidth": 1.5,
        "font.size": 11,
        "axes.labelsize": 12,
        "axes.titlesize": 13,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "lines.antialiased": True,
        "figure.facecolor": "#1a1a1a",
        "axes.facecolor": "#0a0a0a",
        "axes.edgecolor": "#333333",
        "text.color": "#ffffff",
        "xtick.color": "#999999",
        "ytick.color": "#999999",
    })

configure_matplotlib()
