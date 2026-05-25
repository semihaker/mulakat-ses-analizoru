"""Stream management and queuing for audio chunks."""

import threading
from queue import Queue, Empty, Full
from typing import Optional
import numpy as np

from src.utils.logger import setup_logger
from src.config import SES_KUYRUK_MAX

logger = setup_logger(__name__)


class StreamManager:
    """Manages audio stream queuing between capture and analysis threads.

    This class provides thread-safe queue management for audio chunks flowing
    from the capture callback to the analysis thread.
    """

    def __init__(self, queue_maxsize: int = SES_KUYRUK_MAX):
        """Initialize stream manager.

        Args:
            queue_maxsize: Maximum queue size before dropping frames
        """
        self.queue: Queue = Queue(maxsize=queue_maxsize)
        self.queue_maxsize = queue_maxsize
        self._dropped_frames = 0
        self._total_frames = 0
        self._lock = threading.Lock()

        logger.info(f"StreamManager initialized with queue size {queue_maxsize}")

    def put_chunk(self, audio_chunk: np.ndarray, block: bool = False) -> bool:
        """Put audio chunk in queue.

        Args:
            audio_chunk: Audio samples to queue
            block: Whether to block if queue is full

        Returns:
            True if successful, False if dropped due to queue full
        """
        if audio_chunk is None or len(audio_chunk) == 0:
            return False

        self._total_frames += 1

        try:
            self.queue.put(audio_chunk, block=block)
            return True
        except Full:
            with self._lock:
                self._dropped_frames += 1
            if self._dropped_frames % 50 == 0:  # Log every 50 drops
                logger.debug(
                    f"Audio queue full, dropped {self._dropped_frames}/{self._total_frames} frames"
                )
            return False

    def get_chunk(self, timeout: float = 0.1) -> Optional[np.ndarray]:
        """Get next audio chunk from queue.

        Args:
            timeout: Timeout in seconds (reduce blocking)

        Returns:
            Audio chunk or None if queue is empty/timeout
        """
        try:
            return self.queue.get(timeout=timeout)
        except Empty:
            return None

    def queue_size(self) -> int:
        """Get current queue size."""
        return self.queue.qsize()

    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return self.queue.empty()

    def clear(self) -> None:
        """Clear all items from queue."""
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except:
                break

    def get_stats(self) -> dict:
        """Get queue statistics."""
        with self._lock:
            return {
                "total_frames": self._total_frames,
                "dropped_frames": self._dropped_frames,
                "current_queue_size": self.queue_size(),
                "drop_rate": (
                    self._dropped_frames / self._total_frames
                    if self._total_frames > 0
                    else 0
                ),
            }
