"""Alert management for high energy detection."""

import threading
from typing import Callable, Optional
from datetime import datetime

from src.utils.logger import setup_logger
from src.config import DB_UYARI_ESIGI

logger = setup_logger(__name__)


class AlertManager:
    """Manages alerts for detected high-energy events.

    Tracks alert state, prevents alert spam, and triggers callbacks.
    """

    def __init__(
        self,
        threshold_db: float = DB_UYARI_ESIGI,
        debounce_ms: int = 500,
    ):
        """Initialize alert manager.

        Args:
            threshold_db: dB threshold for alert
            debounce_ms: Minimum milliseconds between alert triggers (prevents spam)
        """
        self.threshold_db = threshold_db
        self.debounce_ms = debounce_ms

        self._alert_active = False
        self._last_alert_time: Optional[datetime] = None
        self._lock = threading.Lock()
        self._alert_callback: Optional[Callable] = None
        self._alert_count = 0

        logger.info(f"AlertManager initialized (threshold: {threshold_db} dB)")

    def check_alert(self, db: float) -> bool:
        """Check if alert should trigger.

        Args:
            db: Current dB value

        Returns:
            True if alert should trigger for this value, False otherwise
        """
        with self._lock:
            should_alert = db > self.threshold_db

            if should_alert and not self._alert_active:
                # Alert is newly triggered
                self._alert_active = True
                self._alert_count += 1
                self._last_alert_time = datetime.now()

                logger.warning(f"🚨 ALERT #{self._alert_count}: High energy detected - {db:.1f} dB")
                if self._alert_callback:
                    try:
                        self._alert_callback({
                            "db": db,
                            "threshold": self.threshold_db,
                            "alert_count": self._alert_count,
                        })
                    except Exception as e:
                        logger.error(f"Error in alert callback: {e}")

                return True

            elif not should_alert:
                # Alert is coming down
                self._alert_active = False

            return False

    def is_alert_active(self) -> bool:
        """Check if alert is currently active."""
        with self._lock:
            return self._alert_active

    def set_alert_callback(self, callback: Callable[[dict], None]) -> None:
        """Set callback for alert triggers.

        Args:
            callback: Function called when alert triggers
        """
        self._alert_callback = callback

    def get_alert_count(self) -> int:
        """Get total number of alerts triggered."""
        with self._lock:
            return self._alert_count

    def reset_alerts(self) -> None:
        """Reset alert state."""
        with self._lock:
            self._alert_count = 0
            self._alert_active = False
            self._last_alert_time = None
