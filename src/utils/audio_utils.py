"""Utility functions for audio signal processing."""

import numpy as np
from scipy import signal


def apply_hamming_window(audio_chunk: np.ndarray) -> np.ndarray:
    """Apply Hamming window to audio chunk.

    This reduces spectral leakage in frequency-domain analysis.

    Args:
        audio_chunk: Audio samples

    Returns:
        Windowed audio chunk
    """
    window = signal.windows.hamming(len(audio_chunk))
    return audio_chunk * window


def normalize_audio(audio: np.ndarray, target_range: float = 1.0) -> np.ndarray:
    """Normalize audio to a target range.

    Args:
        audio: Audio samples
        target_range: Maximum absolute value (default: 1.0)

    Returns:
        Normalized audio
    """
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        return (audio / max_val) * target_range
    return audio


def detect_silence(
    audio_chunk: np.ndarray,
    sample_rate: int,
    threshold_db: float = -40,
) -> bool:
    """Detect if audio chunk is mostly silence.

    Args:
        audio_chunk: Audio samples
        sample_rate: Sample rate in Hz
        threshold_db: Silence threshold in dB

    Returns:
        True if audio is silent, False otherwise
    """
    from src.analysis.intensity import calculate_db

    db = calculate_db(audio_chunk)
    return db < threshold_db


def ensure_mono(audio: np.ndarray) -> np.ndarray:
    """Convert stereo audio to mono if needed.

    Args:
        audio: Audio samples (mono or stereo)

    Returns:
        Mono audio
    """
    if audio.ndim == 2:
        return np.mean(audio, axis=1)
    return audio
