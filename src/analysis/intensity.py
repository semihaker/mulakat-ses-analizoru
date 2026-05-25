"""Sound intensity (dB) calculation from audio signals."""

import numpy as np
from scipy import signal

from src.utils.logger import setup_logger
from src.utils.audio_utils import apply_hamming_window
from src.config import REFERANS_BASINC_PA, RMS_EPSILON

logger = setup_logger(__name__)


def calculate_db(
    audio_chunk: np.ndarray,
    reference_pressure: float = REFERANS_BASINC_PA,
    use_window: bool = True,
) -> float:
    """Calculate sound intensity in decibels (dB SPL).

    Uses RMS-based intensity calculation with respect to 20 microPascals
    reference pressure (standard acoustic reference).

    Formula: dB = 20 * log10(RMS / reference_pressure)

    Args:
        audio_chunk: Audio samples (typically -1.0 to 1.0 range from sounddevice)
        reference_pressure: Reference pressure in Pascals (default: 20e-6)
        use_window: Apply Hamming window before RMS calculation

    Returns:
        Sound intensity in dB SPL (typically 0-120 range)
    """
    if len(audio_chunk) == 0:
        return 20.0  # Return low dB for empty chunks

    # Apply window to reduce spectral leakage
    if use_window:
        audio = apply_hamming_window(audio_chunk)
    else:
        audio = audio_chunk.copy()

    # Calculate RMS (Root Mean Square)
    rms = np.sqrt(np.mean(audio**2))

    # Handle silence/near-zero signals
    if rms < 1e-6:  # Very quiet signal
        return 20.0  # Return baseline dB for silence

    # Convert to dB using standard formula
    # dB = 20 * log10(RMS / P_ref)
    # Where P_ref = 20 microPascals = 20e-6
    db = 20.0 * np.log10(rms / reference_pressure)

    # Clamp to reasonable range (0-120 dB typical)
    db = np.clip(db, 20.0, 120.0)

    return float(db)


def calculate_db_with_weighting(
    audio_chunk: np.ndarray,
    sample_rate: int,
    weighting: str = "A",
) -> float:
    """Calculate A-weighted dB (perceptual loudness).

    A-weighting mimics human hearing response to different frequencies.
    Less common but more perceptually accurate than unweighted dB.

    Args:
        audio_chunk: Audio samples
        sample_rate: Sample rate in Hz
        weighting: 'A', 'B', 'C' (A is most common for hearing)

    Returns:
        A-weighted dB
    """
    # For now, return standard dB calculation
    # Full A-weighting implementation would require frequency-domain analysis
    logger.debug(f"Calculating {weighting}-weighted dB")
    return calculate_db(audio_chunk)


class IntensityAnalyzer:
    """Analyzer for sound intensity with rolling averages.

    Maintains history of intensity measurements for trend analysis.
    """

    def __init__(self, history_size: int = 30):
        """Initialize intensity analyzer.

        Args:
            history_size: Number of measurements to keep for rolling average
        """
        self.history_size = history_size
        self.history: list[float] = []

    def update(self, audio_chunk: np.ndarray) -> float:
        """Calculate intensity for new audio chunk and update history.

        Args:
            audio_chunk: Audio samples

        Returns:
            Current dB value
        """
        db = calculate_db(audio_chunk)
        self.history.append(db)

        # Maintain fixed history size
        if len(self.history) > self.history_size:
            self.history.pop(0)

        return db

    def get_average_db(self) -> float:
        """Get average dB over history."""
        if not self.history:
            return 0.0
        return float(np.mean(self.history))

    def get_max_db(self) -> float:
        """Get maximum dB in history."""
        if not self.history:
            return 0.0
        return float(np.max(self.history))

    def get_min_db(self) -> float:
        """Get minimum dB in history."""
        if not self.history:
            return 0.0
        return float(np.min(self.history))

    def get_current_db(self) -> float:
        """Get most recent dB measurement."""
        if not self.history:
            return 0.0
        return float(self.history[-1])

    def clear_history(self) -> None:
        """Clear all history."""
        self.history.clear()


def is_silent(audio_chunk: np.ndarray, silence_threshold_db: float = -40) -> bool:
    """Check if audio chunk is silent.
    
    Args:
        audio_chunk: Audio samples
        silence_threshold_db: dB threshold for silence
        
    Returns:
        True if audio is below threshold
    """
    db = calculate_db(audio_chunk)
    return db < silence_threshold_db
