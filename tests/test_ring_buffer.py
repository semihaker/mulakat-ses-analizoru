"""Unit tests for ring buffer."""

import numpy as np
import pytest
import threading
import time

from src.utils.ring_buffer import RingBuffer


class TestRingBuffer:
    """Tests for RingBuffer class."""

    def test_initialization(self):
        """Test buffer initialization."""
        buf = RingBuffer(100)
        assert len(buf) == 0
        assert buf.maxlen == 100

    def test_append_single(self):
        """Test appending single values."""
        buf = RingBuffer(5)
        buf.append(1.0)
        buf.append(2.0)

        assert len(buf) == 2
        data = buf.get_array()
        assert data[0] == 1.0
        assert data[1] == 2.0

    def test_extend(self):
        """Test extending with array."""
        buf = RingBuffer(10)
        values = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        buf.extend(values)

        assert len(buf) == 5
        data = buf.get_array()
        np.testing.assert_array_equal(data, values)

    def test_circular_behavior(self):
        """Test that buffer wraps around when full."""
        buf = RingBuffer(3)
        buf.extend([1.0, 2.0, 3.0])
        assert buf.is_full()

        buf.append(4.0)  # Should drop the 1.0
        data = buf.get_array()
        np.testing.assert_array_equal(data, [2.0, 3.0, 4.0])

    def test_get_array_copy(self):
        """get_array should return a copy, not reference."""
        buf = RingBuffer(5)
        buf.extend([1.0, 2.0, 3.0])

        data1 = buf.get_array()
        data1[0] = 999.0  # Modify the returned array

        data2 = buf.get_array()
        assert data2[0] == 1.0  # Original should be unchanged

    def test_clear(self):
        """Test clearing buffer."""
        buf = RingBuffer(10)
        buf.extend([1.0, 2.0, 3.0])
        assert len(buf) == 3

        buf.clear()
        assert len(buf) == 0

    def test_thread_safety(self):
        """Test thread-safe concurrent access."""
        buf = RingBuffer(100)
        results = []

        def writer():
            for i in range(50):
                buf.append(float(i))

        def reader():
            for _ in range(50):
                data = buf.get_array()
                results.append(len(data))

        t1 = threading.Thread(target=writer)
        t2 = threading.Thread(target=reader)

        t1.start()
        t2.start()

        t1.join()
        t2.join()

        # Should have valid reads without crashes
        assert len(results) > 0
        assert all(r >= 0 for r in results)

    def test_empty_get_array(self):
        """Getting from empty buffer should return empty array."""
        buf = RingBuffer(10)
        data = buf.get_array()
        assert len(data) == 0

    def test_dtype_preservation(self):
        """Test that data type is float32."""
        buf = RingBuffer(10)
        buf.extend(np.array([1.0, 2.0, 3.0]))
        data = buf.get_array()
        assert data.dtype == np.float32
