"""Video processing service with threaded capture."""
import cv2
import numpy as np
import time
import asyncio
from queue import Queue, Empty
from threading import Thread
from collections import deque
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ThreadedVideoCapture:
    """
    Threaded video capture to separate I/O-bound frame capture
    from compute-bound processing.
    """
    
    def __init__(self, source: str, queue_size: int = 3):
        """
        Initialize threaded video capture.
        
        Args:
            source: Video file path or RTSP URL
            queue_size: Maximum frames to buffer
        """
        self.stream = cv2.VideoCapture(source)
        if not self.stream.isOpened():
            raise ValueError(f"Cannot open video source: {source}")
        
        self.stopped = False
        self.queue = Queue(maxsize=queue_size)
        
        # Get video properties
        self.fps = self.stream.get(cv2.CAP_PROP_FPS)
        self.width = int(self.stream.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.stream.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        logger.info(f"Video source: {source} ({self.width}x{self.height} @ {self.fps} FPS)")
        
        # Warm up
        self.stream.read()
    
    def start(self):
        """Start the capture thread."""
        Thread(target=self._update, daemon=True).start()
        return self
    
    def _update(self):
        """Background thread that captures frames."""
        while not self.stopped:
            if not self.queue.full():
                ret, frame = self.stream.read()
                if not ret:
                    logger.warning("End of video stream reached, looping...")
                    # Loop video for mock data
                    self.stream.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.stream.read()
                    if not ret:
                        logger.error("Cannot read video after reset")
                        self.stop()
                        return
                
                self.queue.put(frame)
            else:
                time.sleep(0.001)  # Prevent CPU spinning
    
    def read(self) -> Optional[np.ndarray]:
        """Read a frame from the queue."""
        try:
            return self.queue.get(timeout=1.0)
        except Empty:
            logger.warning("Frame queue empty")
            return None
    
    def stop(self):
        """Stop the capture thread and release resources."""
        self.stopped = True
        if self.stream.isOpened():
            self.stream.release()
        logger.info("Video capture stopped")
    
    def is_running(self) -> bool:
        """Check if capture is running."""
        return not self.stopped


class PerformanceMonitor:
    """Monitor processing performance."""
    
    def __init__(self, window_size: int = 100):
        """
        Initialize performance monitor.
        
        Args:
            window_size: Number of samples to keep for statistics
        """
        self.times = {
            'inference': deque(maxlen=window_size),
            'tracking': deque(maxlen=window_size),
            'occupancy': deque(maxlen=window_size),
            'total': deque(maxlen=window_size)
        }
    
    def record(self, operation: str, duration: float):
        """Record operation duration."""
        if operation in self.times:
            self.times[operation].append(duration)
    
    def get_stats(self) -> dict:
        """Get performance statistics."""
        stats = {}
        for operation, times in self.times.items():
            if times:
                sorted_times = sorted(times)
                stats[operation] = {
                    'mean': sum(times) / len(times),
                    'min': min(times),
                    'max': max(times),
                    'p95': sorted_times[int(len(times) * 0.95)] if len(times) > 0 else 0
                }
            else:
                stats[operation] = {'mean': 0, 'min': 0, 'max': 0, 'p95': 0}
        return stats
    
    def get_fps(self) -> float:
        """Calculate current FPS."""
        if not self.times['total']:
            return 0.0
        avg_time = sum(self.times['total']) / len(self.times['total'])
        return 1.0 / avg_time if avg_time > 0 else 0.0

