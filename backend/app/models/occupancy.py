"""Occupancy detection with temporal smoothing."""
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class OccupancyDetector:
    """
    Detects parking space occupancy with temporal smoothing.
    Uses exponential moving average and hysteresis to reduce flickering.
    """
    
    def __init__(self, parking_spaces: list, alpha: float = 0.3,
                 hysteresis: tuple = (0.15, 0.25), cooldown: int = 15):
        """
        Initialize occupancy detector.
        
        Args:
            parking_spaces: List of parking space definitions
            alpha: EMA smoothing factor (0-1), lower = more smoothing
            hysteresis: (low_thresh, high_thresh) for state transitions
            cooldown: Minimum frames before state change
        """
        self.spaces = parking_spaces
        self.alpha = alpha
        self.low_thresh, self.high_thresh = hysteresis
        self.cooldown = cooldown
        
        # State storage
        num_spaces = len(parking_spaces)
        self.occupancy_scores = {i: 0.0 for i in range(num_spaces)}
        self.occupancy_states = {i: False for i in range(num_spaces)}
        self.state_change_frames = {i: 0 for i in range(num_spaces)}
        
        logger.info(f"Initialized occupancy detector for {num_spaces} spaces")
    
    def update(self, detections: Dict[int, dict], frame_id: int) -> Dict[int, dict]:
        """
        Update occupancy with new detections.
        
        Args:
            detections: Dict from ParkingSpaceDetector.compute_occupancy()
            frame_id: Current frame number
            
        Returns:
            Dict {space_id: {'occupied': bool, 'confidence': float, 'raw_detection': bool}}
        """
        updated_occupancy = {}
        
        for space_id, detection in detections.items():
            # Get current detection score (use IoU as confidence)
            current_score = detection['iou'] if detection['occupied'] else 0.0
            
            # Apply exponential moving average
            prev_score = self.occupancy_scores[space_id]
            self.occupancy_scores[space_id] = (
                self.alpha * current_score + (1 - self.alpha) * prev_score
            )
            
            # Apply hysteresis for state transitions
            avg_score = self.occupancy_scores[space_id]
            current_state = self.occupancy_states[space_id]
            
            # Determine new state with hysteresis
            if current_state:  # Currently occupied
                new_state = avg_score >= self.low_thresh
            else:  # Currently free
                new_state = avg_score > self.high_thresh
            
            # Apply cooldown period for state changes
            if new_state != current_state:
                frames_since_change = frame_id - self.state_change_frames[space_id]
                if frames_since_change > self.cooldown:
                    self.occupancy_states[space_id] = new_state
                    self.state_change_frames[space_id] = frame_id
                    logger.debug(
                        f"Space {space_id}: state changed to "
                        f"{'occupied' if new_state else 'free'} "
                        f"(score: {avg_score:.3f})"
                    )
            
            updated_occupancy[space_id] = {
                'occupied': self.occupancy_states[space_id],
                'confidence': avg_score,
                'raw_detection': detection['occupied']
            }
        
        return updated_occupancy
    
    def reset(self):
        """Reset all state."""
        num_spaces = len(self.spaces)
        self.occupancy_scores = {i: 0.0 for i in range(num_spaces)}
        self.occupancy_states = {i: False for i in range(num_spaces)}
        self.state_change_frames = {i: 0 for i in range(num_spaces)}
        logger.info("Reset occupancy detector state")

