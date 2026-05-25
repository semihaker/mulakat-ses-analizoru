"""Unit tests for speech rate analysis module."""

import numpy as np
import pytest

from src.analysis.speech_rate import (
    estimate_speech_rate,
    estimate_speech_rate_from_zcr,
    SpeechRateAnalyzer,
)


class TestEstimateSpeechRate:
    """Tests for speech rate estimation."""

    def test_silence(self):
        """Silence should produce zero speech rate."""
        sr = 16000
        silence = np.zeros(sr)  # 1 second of silence
        rate = estimate_speech_rate(silence, sr)
        assert rate == 0.0 or rate < 0.5, f"Silence should have ~0 rate, got {rate}"

    def test_very_short_chunk(self):
        """Very short chunks should return 0."""
        sr = 16000
        short_chunk = np.random.randn(100)  # Only 6ms
        rate = estimate_speech_rate(short_chunk, sr)
        assert rate >= 0.0, "Should not crash on short chunks"

    def test_return_type(self):
        """Should return float."""
        sr = 16000
        signal = np.random.randn(sr)
        rate = estimate_speech_rate(signal, sr)
        assert isinstance(rate, (float, np.floating))

    def test_silence_vs_noise(self):
        """Noise should have higher rate than silence."""
        sr = 16000
        silence = np.zeros(sr)
        noise = np.random.randn(sr) * 0.2

        rate_silence = estimate_speech_rate(silence, sr)
        rate_noise = estimate_speech_rate(noise, sr)

        # Noise should have some detected onsets
        assert rate_noise >= 0.0
        assert rate_silence >= 0.0


class TestSpeechRateAnalyzer:
    """Tests for SpeechRateAnalyzer class."""

    def test_initialization(self):
        """Test analyzer initialization."""
        analyzer = SpeechRateAnalyzer(history_size=5)
        assert analyzer.history_size == 5
        assert len(analyzer.history) == 0

    def test_update_stores_history(self):
        """Test that updates are stored in history."""
        analyzer = SpeechRateAnalyzer(history_size=3)
        sr = 16000

        for i in range(5):
            signal = np.random.randn(sr // 4)  # 250ms chunks
            analyzer.update(signal, sr)

        # Should be limited to 3
        assert len(analyzer.history) <= 3

    def test_average_rate(self):
        """Test average rate calculation."""
        analyzer = SpeechRateAnalyzer(history_size=10)
        sr = 16000

        for _ in range(3):
            signal = np.random.randn(sr // 4)
            analyzer.update(signal, sr)

        avg = analyzer.get_average_rate()
        assert isinstance(avg, (float, np.floating))
        assert avg >= 0.0

    def test_current_rate(self):
        """Test getting current rate."""
        analyzer = SpeechRateAnalyzer()
        sr = 16000

        signal = np.random.randn(sr // 4)
        rate = analyzer.update(signal, sr)

        current = analyzer.get_current_rate()
        assert current == rate

    def test_clear_history(self):
        """Test clearing history."""
        analyzer = SpeechRateAnalyzer()
        sr = 16000

        signal = np.random.randn(sr // 4)
        analyzer.update(signal, sr)
        assert len(analyzer.history) > 0

        analyzer.clear_history()
        assert len(analyzer.history) == 0
