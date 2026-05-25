"""Thread-safe circular buffer for audio waveform storage."""

import threading
from collections import deque
from typing import Optional

import numpy as np


class RingBuffer:
    """A thread-safe circular buffer for storing audio samples.

    This buffer maintains a fixed-size window of the most recent audio samples.
    It's designed for real-time visualization of waveforms without memory growth.

    Attributes:
        maxlen: Maximum number of samples to store
    """

    def __init__(self, maxlen: int):
        """Initialize the ring buffer.

        Args:
            maxlen: Maximum number of samples to store
        """
        self.maxlen = maxlen
        self._buffer = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def append(self, value: float) -> None:
        """Add a single sample to the buffer.

        Args:
            value: Audio sample value
        """
        with self._lock:
            self._buffer.append(value)

    def extend(self, values: np.ndarray) -> None:
        """Add multiple samples to the buffer.

        Args:
            values: Array of audio samples
        """
        with self._lock:
            self._buffer.extend(values)

    def get_array(self) -> np.ndarray:
        """Get current buffer contents as a numpy array.

        Returns:
            Copy of buffer contents as numpy array
        """
        with self._lock:
            return np.array(list(self._buffer), dtype=np.float32)

    def clear(self) -> None:
        """Clear all samples from the buffer."""
        with self._lock:
            self._buffer.clear()

    def __len__(self) -> int:
        """Get current number of samples in buffer."""
        with self._lock:
            return len(self._buffer)

    def is_full(self) -> bool:
        """Check if buffer has reached maximum capacity."""
        with self._lock:
            return len(self._buffer) == self.maxlen
