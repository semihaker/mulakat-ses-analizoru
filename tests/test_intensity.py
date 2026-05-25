"""Unit tests for intensity analysis module."""

import numpy as np
import pytest

from src.analysis.intensity import calculate_db, IntensityAnalyzer


class TestCalculateDB:
    """Tests for dB calculation from audio chunks."""

    def test_silence(self):
        """Silence should produce low dB value."""
        silence = np.zeros(1000)
        db = calculate_db(silence)
        assert db <= 20.0, f"Silence should produce baseline dB (20.0), got {db}"

    def test_reference_signal(self):
        """Test with a known reference signal."""
        # 1000 Hz sine wave at reference pressure
        sr = 16000
        freq = 1000
        duration = 0.1  # 100ms
        t = np.arange(int(sr * duration)) / sr
        # 20 microPascals amplitude
        reference_signal = 20e-6 * np.sin(2 * np.pi * freq * t)
        db = calculate_db(reference_signal)
        # Should be close to 0 dB SPL
        assert -5 < db < 5, f"Reference signal dB should be ~0, got {db}"

    def test_amplitude_doubling(self):
        """Doubling amplitude should increase dB by ~6 dB."""
        signal1 = np.random.randn(1000) * 0.1
        signal2 = signal1 * 2

        db1 = calculate_db(signal1)
        db2 = calculate_db(signal2)

        db_diff = db2 - db1
        # 20 * log10(2) = 6.02 dB
        assert 5.5 < db_diff < 6.5, f"Doubling should increase by ~6 dB, got {db_diff}"

    def test_empty_chunk(self):
        """Empty chunk should not crash."""
        empty = np.array([])
        db = calculate_db(empty)
        assert db == 20.0, f"Empty chunk should return 20.0, got {db}"

    def test_hamming_window_application(self):
        """Hamming window should reduce edge artifacts."""
        signal = np.random.randn(2048)
        db_windowed = calculate_db(signal, use_window=True)
        db_unwindowed = calculate_db(signal, use_window=False)
        # Both should be non-negative
        assert db_windowed >= 0
        assert db_unwindowed >= 0


class TestIntensityAnalyzer:
    """Tests for IntensityAnalyzer class."""

    def test_initialization(self):
        """Test analyzer initialization."""
        analyzer = IntensityAnalyzer(history_size=10)
        assert analyzer.history_size == 10
        assert len(analyzer.history) == 0

    def test_update_and_history(self):
        """Test updating analyzer and history tracking."""
        analyzer = IntensityAnalyzer(history_size=5)
        for i in range(10):
            signal = np.random.randn(1000) * (0.1 * (i + 1))
            analyzer.update(signal)

        # History should be limited to 5
        assert len(analyzer.history) == 5

    def test_rolling_average(self):
        """Test rolling average calculation."""
        analyzer = IntensityAnalyzer(history_size=3)

        signal1 = np.ones(1000) * 0.1
        signal2 = np.ones(1000) * 0.2
        signal3 = np.ones(1000) * 0.3

        db1 = analyzer.update(signal1)
        db2 = analyzer.update(signal2)
        db3 = analyzer.update(signal3)

        avg = analyzer.get_average_db()
        expected_avg = (db1 + db2 + db3) / 3
        assert abs(avg - expected_avg) < 0.1

    def test_max_min_tracking(self):
        """Test max/min dB tracking."""
        analyzer = IntensityAnalyzer()

        signal1 = np.ones(1000) * 0.1
        signal2 = np.ones(1000) * 0.5
        signal3 = np.ones(1000) * 0.2

        db1 = analyzer.update(signal1)
        db2 = analyzer.update(signal2)
        db3 = analyzer.update(signal3)

        max_db = analyzer.get_max_db()
        assert max_db == max(db1, db2, db3)

    def test_clear_history(self):
        """Test clearing history."""
        analyzer = IntensityAnalyzer()
        signal = np.ones(1000) * 0.1
        analyzer.update(signal)
        assert len(analyzer.history) > 0

        analyzer.clear_history()
        assert len(analyzer.history) == 0
