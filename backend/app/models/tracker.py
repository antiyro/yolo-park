"""ByteTrack implementation for vehicle tracking."""
import numpy as np
from typing import List, Dict
from scipy.optimize import linear_sum_assignment
import logging

logger = logging.getLogger(__name__)


class Track:
    """Represents a single tracked object."""
    
    def __init__(self, detection: np.ndarray, track_id: int):
        """
        Initialize a track.
        
        Args:
            detection: [x1, y1, x2, y2, confidence]
            track_id: Unique track identifier
        """
        self.track_id = track_id
        self.bbox = detection[:4]
        self.score = detection[4]
        self.is_activated = True
        self.frame_id = 0
        self.tracklet_len = 0
        
    def update(self, detection: np.ndarray, frame_id: int):
        """Update track with new detection."""
        self.bbox = detection[:4]
        self.score = detection[4]
        self.is_activated = True
        self.frame_id = frame_id
        self.tracklet_len += 1


class ByteTracker:
    """
    ByteTrack: Multi-Object Tracking by Associating Every Detection Box.
    Simplified implementation for parking detection.
    """
    
    def __init__(self, track_thresh: float = 0.5, match_thresh: float = 0.8,
                 frame_rate: int = 30, max_time_lost: int = 30):
        """
        Initialize ByteTracker.
        
        Args:
            track_thresh: Detection confidence threshold for high confidence detections
            match_thresh: IoU threshold for matching
            frame_rate: Video frame rate
            max_time_lost: Maximum frames before removing lost tracks
        """
        self.track_thresh = track_thresh
        self.match_thresh = match_thresh
        self.frame_rate = frame_rate
        self.max_time_lost = max_time_lost
        
        self.tracked_stracks: List[Track] = []
        self.lost_stracks: List[Track] = []
        self.removed_stracks: List[Track] = []
        
        self.frame_id = 0
        self.track_id_count = 0
        
    def update(self, detections: np.ndarray) -> List[Dict]:
        """
        Update tracker with new detections.
        
        Args:
            detections: Nx5 array [x1, y1, x2, y2, conf]
            
        Returns:
            List of active tracks with IDs and bounding boxes
        """
        self.frame_id += 1
        
        if len(detections) == 0:
            # Mark tracks as lost
            for track in self.tracked_stracks:
                if self.frame_id - track.frame_id > self.max_time_lost:
                    self.removed_stracks.append(track)
            
            self.tracked_stracks = [
                t for t in self.tracked_stracks 
                if self.frame_id - t.frame_id <= self.max_time_lost
            ]
            
            return self._format_output()
        
        # Separate high and low confidence detections
        high_dets = detections[detections[:, 4] >= self.track_thresh]
        low_dets = detections[detections[:, 4] < self.track_thresh]
        
        # First association: high confidence detections with tracked tracks
        matches, unmatched_tracks, unmatched_dets = self._associate(
            self.tracked_stracks, high_dets, self.match_thresh
        )
        
        # Update matched tracks
        for track_idx, det_idx in matches:
            self.tracked_stracks[track_idx].update(high_dets[det_idx], self.frame_id)
        
        # Second association: low confidence with unmatched tracks
        if len(low_dets) > 0 and len(unmatched_tracks) > 0:
            unmatched_track_objs = [self.tracked_stracks[i] for i in unmatched_tracks]
            matches_low, _, _ = self._associate(
                unmatched_track_objs, low_dets, self.match_thresh * 0.5
            )
            
            for track_idx, det_idx in matches_low:
                orig_idx = unmatched_tracks[track_idx]
                self.tracked_stracks[orig_idx].update(low_dets[det_idx], self.frame_id)
        
        # Create new tracks for unmatched high-confidence detections
        for det_idx in unmatched_dets:
            if high_dets[det_idx][4] > self.track_thresh:
                new_track = Track(high_dets[det_idx], self.track_id_count)
                new_track.frame_id = self.frame_id
                self.track_id_count += 1
                self.tracked_stracks.append(new_track)
        
        # Remove lost tracks
        self.tracked_stracks = [
            t for t in self.tracked_stracks 
            if self.frame_id - t.frame_id <= self.max_time_lost
        ]
        
        return self._format_output()
    
    def _associate(self, tracks: List[Track], detections: np.ndarray,
                   threshold: float) -> tuple:
        """
        Associate tracks with detections using IoU and Hungarian algorithm.
        
        Returns:
            Tuple of (matches, unmatched_tracks, unmatched_detections)
        """
        if len(tracks) == 0 or len(detections) == 0:
            return [], list(range(len(tracks))), list(range(len(detections)))
        
        # Compute IoU matrix
        iou_matrix = np.zeros((len(tracks), len(detections)))
        for i, track in enumerate(tracks):
            for j, det in enumerate(detections):
                iou_matrix[i, j] = self._iou(track.bbox, det[:4])
        
        # Hungarian matching - maximize IoU (minimize -IoU)
        if iou_matrix.size > 0:
            row_ind, col_ind = linear_sum_assignment(-iou_matrix)
            
            matches = []
            unmatched_tracks = list(range(len(tracks)))
            unmatched_dets = list(range(len(detections)))
            
            for r, c in zip(row_ind, col_ind):
                if iou_matrix[r, c] >= threshold:
                    matches.append((r, c))
                    if r in unmatched_tracks:
                        unmatched_tracks.remove(r)
                    if c in unmatched_dets:
                        unmatched_dets.remove(c)
            
            return matches, unmatched_tracks, unmatched_dets
        
        return [], list(range(len(tracks))), list(range(len(detections)))
    
    def _format_output(self) -> List[Dict]:
        """Format tracked objects for output."""
        return [
            {
                'id': t.track_id,
                'bbox': t.bbox.tolist(),
                'score': float(t.score)
            }
            for t in self.tracked_stracks if t.is_activated
        ]
    
    @staticmethod
    def _iou(bbox1: np.ndarray, bbox2: np.ndarray) -> float:
        """Compute IoU between two bounding boxes."""
        x1 = max(bbox1[0], bbox2[0])
        y1 = max(bbox1[1], bbox2[1])
        x2 = min(bbox1[2], bbox2[2])
        y2 = min(bbox1[3], bbox2[3])
        
        intersection = max(0, x2 - x1) * max(0, y2 - y1)
        area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
        area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0

