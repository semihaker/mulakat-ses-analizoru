"""Speech rate estimation from audio signals."""

import numpy as np
import librosa

from src.utils.logger import setup_logger
from src.config import ORNEKLEME_HIZI, KONUSMA_HIZI_GECMISI

logger = setup_logger(__name__)


def estimate_speech_rate(
    audio_chunk: np.ndarray,
    sample_rate: int = ORNEKLEME_HIZI,
) -> float:
    """Estimate speech rate using onset detection.

    Detects phoneme/syllable onsets using energy peaks. The onset rate
    approximates syllables per second, which correlates with speech rate.

    Typical speech: 2-5 syllables/second (120-300 syllables/minute)

    Args:
        audio_chunk: Audio samples
        sample_rate: Sample rate in Hz

    Returns:
        Estimated onsets per second (approximates syllables/second)
    """
    if len(audio_chunk) < sample_rate // 10:  # Need at least 100ms
        return 0.0

    try:
        # Calculate onset strength envelope
        onset_env = librosa.onset.onset_strength(y=audio_chunk, sr=sample_rate)

        # Detect onsets in the strength envelope
        onsets = librosa.onset.onset_detect(
            onset_envelope=onset_env,
            sr=sample_rate,
            units="samples",
        )

        if len(onsets) == 0:
            return 0.0

        # Duration of audio chunk in seconds
        duration_seconds = len(audio_chunk) / sample_rate

        # Onsets per second
        onsets_per_second = len(onsets) / duration_seconds

        return float(onsets_per_second)

    except Exception as e:
        logger.warning(f"Error in speech rate estimation: {e}")
        return 0.0


def estimate_speech_rate_from_zcr(
    audio_chunk: np.ndarray,
    sample_rate: int = ORNEKLEME_HIZI,
) -> float:
    """Alternative: Estimate speech rate using zero-crossing rate.

    ZCR-based approach detects transitions in voiced/unvoiced speech.
    Less accurate than onset detection but faster.

    Args:
        audio_chunk: Audio samples
        sample_rate: Sample rate in Hz

    Returns:
        Estimated onsets per second
    """
    if len(audio_chunk) < sample_rate // 10:
        return 0.0

    try:
        zcr = librosa.feature.zero_crossing_rate(audio_chunk)[0]

        # Simple peak detection in ZCR (frames with high transitions)
        threshold = np.mean(zcr) + np.std(zcr)
        peaks = np.where(zcr > threshold)[0]

        # Convert frame indices to time
        frame_length = len(audio_chunk) / len(zcr)
        duration_seconds = len(audio_chunk) / sample_rate

        onsets_per_second = len(peaks) / duration_seconds
        return float(max(0, onsets_per_second))

    except Exception as e:
        logger.warning(f"Error in ZCR-based speech rate estimation: {e}")
        return 0.0


class SpeechRateAnalyzer:
    """Analyzer for speech rate with rolling history."""

    def __init__(self, history_size: int = KONUSMA_HIZI_GECMISI):
        """Initialize speech rate analyzer.

        Args:
            history_size: Number of measurements to keep
        """
        self.history_size = history_size
        self.history: list[float] = []

    def update(
        self,
        audio_chunk: np.ndarray,
        sample_rate: int = ORNEKLEME_HIZI,
        method: str = "onset",
    ) -> float:
        """Calculate speech rate for new audio chunk.

        Args:
            audio_chunk: Audio samples
            sample_rate: Sample rate in Hz
            method: 'onset' or 'zcr' estimation method

        Returns:
            Current speech rate (onsets/second)
        """
        if method == "zcr":
            rate = estimate_speech_rate_from_zcr(audio_chunk, sample_rate)
        else:  # default to onset
            rate = estimate_speech_rate(audio_chunk, sample_rate)

        self.history.append(rate)

        # Maintain fixed history size
        if len(self.history) > self.history_size:
            self.history.pop(0)

        return rate

    def get_average_rate(self) -> float:
        """Get average speech rate over history."""
        if not self.history:
            return 0.0
        return float(np.mean(self.history))

    def get_current_rate(self) -> float:
        """Get most recent speech rate."""
        if not self.history:
            return 0.0
        return float(self.history[-1])

    def clear_history(self) -> None:
        """Clear all history."""
        self.history.clear()
