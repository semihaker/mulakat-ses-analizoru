"""Microphone audio input wrapper using sounddevice."""

from typing import Callable, Optional
import sounddevice as sd
import numpy as np

from src.utils.logger import setup_logger
from src.config import ORNEKLEME_HIZI, BLOK_BOYUTU, KANAL_SAYISI

logger = setup_logger(__name__)


class MicrophoneCapture:
    """Captures audio from microphone using sounddevice library.

    This class manages a continuous audio stream with a callback-based approach
    for non-blocking real-time audio capture with proper normalization.

    Attributes:
        sample_rate: Sample rate in Hz
        blocksize: Number of samples per callback
        channels: Number of audio channels (1 for mono)
    """

    def __init__(
        self,
        sample_rate: int = ORNEKLEME_HIZI,
        blocksize: int = BLOK_BOYUTU,
        channels: int = KANAL_SAYISI,
        device: Optional[int] = None,
    ):
        """Initialize microphone capture.

        Args:
            sample_rate: Sample rate in Hz
            blocksize: Samples per callback block
            channels: Number of channels (1 for mono)
            device: Device ID (None for default)
        """
        self.sample_rate = sample_rate
        self.blocksize = blocksize
        self.channels = channels
        self.device = self._find_best_device(device)
        self.stream: Optional[sd.InputStream] = None
        self._is_running = False

        logger.info(f"Initialized MicrophoneCapture: sr={sample_rate}, blocksize={blocksize}, channels={channels}, device={self.device}")

    def _find_best_device(self, preferred_device: Optional[int]) -> Optional[int]:
        """Find the best input device.

        Args:
            preferred_device: Preferred device ID or None for auto-selection

        Returns:
            Device ID to use
        """
        if preferred_device is not None:
            try:
                dev_info = sd.query_devices(preferred_device)
                if dev_info["max_input_channels"] > 0:
                    logger.info(f"Using device {preferred_device}: {dev_info['name']}")
                    return preferred_device
            except:
                pass

        # Find default input device
        try:
            default_device = sd.default.device[0]
            dev_info = sd.query_devices(default_device)
            logger.info(f"Using default device {default_device}: {dev_info['name']}")
            return default_device
        except:
            logger.warning("Could not find input device, using system default (None)")
            return None

    def start(self, callback: Callable) -> None:
        """Start capturing audio.

        Args:
            callback: Function to call for each audio block.
                     Signature: callback(audio_chunk: np.ndarray) where audio_chunk is normalized [-1, 1]
        """
        if self._is_running:
            logger.warning("Microphone capture already running")
            return

        try:
            # Create wrapper callback that extracts and normalizes audio data
            def audio_callback(indata, frames, time_info, status):
                if status:
                    logger.warning(f"Audio callback status: {status}")

                try:
                    # Extract audio chunk (convert to 1D for mono)
                    if indata.shape[1] > 1:
                        # Multiple channels - convert to mono
                        audio_chunk = np.mean(indata, axis=1, dtype=np.float32)
                    else:
                        # Single channel
                        audio_chunk = indata[:, 0].astype(np.float32).copy()

                    # Ensure normalization is in [-1, 1] range
                    # sounddevice should already provide this, but verify
                    max_abs = np.max(np.abs(audio_chunk))
                    if max_abs > 0 and max_abs > 1.1:  # Slightly above 1 to handle rounding
                        logger.warning(f"Audio clipping detected: {max_abs}, normalizing")
                        audio_chunk = audio_chunk / (max_abs * 1.05)

                    # Call user callback with normalized audio
                    callback(audio_chunk)

                except Exception as e:
                    logger.error(f"Error in audio callback: {e}")

            logger.info(f"Starting microphone capture on device {self.device}...")
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.blocksize,
                channels=self.channels,
                callback=audio_callback,
                device=self.device,
                dtype="float32",
                latency="low",
            )
            self.stream.start()
            self._is_running = True
            logger.info("✓ Microphone capture started successfully")

        except Exception as e:
            logger.error(f"Failed to start microphone capture: {e}")
            raise

    def stop(self) -> None:
        """Stop capturing audio."""
        if not self._is_running:
            return

        try:
            if self.stream:
                self.stream.stop(ignore_errors=True)
                self.stream.close()
                self.stream = None
            self._is_running = False
            logger.info("Microphone capture stopped")
        except Exception as e:
            logger.error(f"Error stopping microphone capture: {e}")

    def is_running(self) -> bool:
        """Check if capture is currently running."""
        return self._is_running

    @staticmethod
    def list_devices() -> None:
        """Print available audio input devices (ASCII only)."""
        import unicodedata
        def to_ascii(text):
            return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
        logger.info("=" * 70)
        logger.info("Available audio input devices:")
        logger.info("=" * 70)
        try:
            devices = sd.query_devices()
            default_in, default_out = sd.default.device
            for i, device in enumerate(devices):
                if device["max_input_channels"] > 0:
                    marker = " (DEFAULT)" if i == default_in else ""
                    name_ascii = to_ascii(device['name'])
                    logger.info(
                        f"  [{i}] {name_ascii} "
                        f"(channels: {device['max_input_channels']}, "
                        f"sr: {device['default_samplerate']:.0f} Hz){marker}"
                    )
            logger.info("=" * 70)
        except Exception as e:
            logger.error(f"Error listing devices: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
