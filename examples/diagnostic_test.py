"""Quick diagnostic test of the audio analyzer."""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.logger import setup_logger
from src.utils.ring_buffer import RingBuffer
from src.analysis.intensity import calculate_db, IntensityAnalyzer
from src.analysis.speech_rate import estimate_speech_rate, SpeechRateAnalyzer
from src.capture.microphone import MicrophoneCapture

logger = setup_logger(__name__)


def test_ring_buffer():
    """Test ring buffer functionality."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 1: Ring Buffer")
    logger.info("=" * 70)
    
    buf = RingBuffer(100)
    test_data = np.random.randn(50).astype(np.float32)
    
    buf.extend(test_data)
    retrieved = buf.get_array()
    
    assert len(retrieved) == 50, f"Expected 50 samples, got {len(retrieved)}"
    assert np.allclose(retrieved, test_data), "Data mismatch"
    logger.info("✓ Ring buffer test PASSED")


def test_db_calculation():
    """Test dB calculation."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 2: dB Calculation")
    logger.info("=" * 70)
    
    # Test silence
    silence = np.zeros(1000)
    db_silence = calculate_db(silence)
    logger.info(f"  Silence dB: {db_silence:.1f}")
    assert db_silence <= 20.0, f"Silence should produce baseline dB, got {db_silence}"
    
    # Test with known amplitude
    signal = np.ones(1000) * 0.1
    db_signal = calculate_db(signal)
    logger.info(f"  0.1 amplitude dB: {db_signal:.1f}")
    assert 0 < db_signal < 100, f"dB value {db_signal} is out of range"
    
    logger.info("✓ dB calculation test PASSED")


def test_intensity_analyzer():
    """Test intensity analyzer."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 3: Intensity Analyzer")
    logger.info("=" * 70)
    
    analyzer = IntensityAnalyzer(history_size=10)
    
    # Add some test data
    for i in range(5):
        signal = np.random.randn(1000) * (0.05 + i * 0.02)
        db = analyzer.update(signal)
        logger.info(f"  Update {i+1}: {db:.1f} dB")
    
    avg = analyzer.get_average_db()
    logger.info(f"  Average: {avg:.1f} dB")
    
    assert len(analyzer.history) == 5, "History size mismatch"
    logger.info("✓ Intensity analyzer test PASSED")


def test_speech_rate():
    """Test speech rate estimation."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 4: Speech Rate Estimation")
    logger.info("=" * 70)
    
    sr = 16000
    
    # Test with silence
    silence = np.zeros(sr)
    rate_silence = estimate_speech_rate(silence, sr)
    logger.info(f"  Silence speech rate: {rate_silence:.2f} onsets/sec")
    
    # Test with noise
    noise = np.random.randn(sr) * 0.1
    rate_noise = estimate_speech_rate(noise, sr)
    logger.info(f"  Noise speech rate: {rate_noise:.2f} onsets/sec")
    
    logger.info("✓ Speech rate test PASSED")


def test_microphone_devices():
    """List available microphone devices."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 5: Audio Device Detection")
    logger.info("=" * 70)
    
    MicrophoneCapture.list_devices()
    logger.info("✓ Device listing PASSED")


def main():
    """Run all diagnostic tests."""
    logger.info("\n\n" + "🔧 " * 35)
    logger.info("AUDIO ANALYZER - DIAGNOSTIC TESTS")
    logger.info("🔧 " * 35)
    
    try:
        test_ring_buffer()
        test_db_calculation()
        test_intensity_analyzer()
        test_speech_rate()
        test_microphone_devices()
        
        logger.info("\n" + "=" * 70)
        logger.info("✅ ALL TESTS PASSED!")
        logger.info("=" * 70 + "\n")
        
    except Exception as e:
        logger.error(f"\n❌ TEST FAILED: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
