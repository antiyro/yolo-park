"""YOLO-based parking space detector."""
import numpy as np
import torch
from ultralytics import YOLO
from typing import List, Tuple, Dict
import logging

logger = logging.getLogger(__name__)


class ParkingSpaceDetector:
    """Detects vehicles and matches them to parking spaces."""
    
    # COCO vehicle classes
    VEHICLE_CLASSES = [2, 5, 7]  # car, bus, truck
    
    def __init__(self, model_path: str, parking_spaces: List[dict], 
                 conf_threshold: float = 0.25, iou_threshold: float = 0.45):
        """
        Initialize the parking space detector.
        
        Args:
            model_path: Path to YOLO model weights
            parking_spaces: List of parking space definitions with polygons
            conf_threshold: Confidence threshold for detections
            iou_threshold: IoU threshold for NMS
        """
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        logger.info(f"Initializing YOLO model on {self.device}")
        
        self.model = YOLO(model_path)
        self.model.to(self.device)
        
        self.spaces = parking_spaces
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        
        logger.info(f"Loaded {len(parking_spaces)} parking spaces")
    
    def detect(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Run YOLO inference and extract vehicle detections.
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            Tuple of (bounding_boxes, confidences)
            bounding_boxes: Nx4 array [x1, y1, x2, y2]
            confidences: N array of confidence scores
        """
        results = self.model(
            frame,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            verbose=False
        )[0]
        
        if len(results.boxes) == 0:
            return np.array([]), np.array([])
        
        # Extract detections
        boxes = results.boxes.xyxy.cpu().numpy()
        confs = results.boxes.conf.cpu().numpy()
        classes = results.boxes.cls.cpu().numpy()
        
        # Filter for vehicles only
        vehicle_mask = np.isin(classes, self.VEHICLE_CLASSES)
        vehicle_boxes = boxes[vehicle_mask]
        vehicle_confs = confs[vehicle_mask]
        
        return vehicle_boxes, vehicle_confs
    
    def compute_occupancy(self, vehicle_boxes: np.ndarray, 
                         iou_threshold: float = 0.3) -> Dict[int, dict]:
        """
        Match vehicles to parking spaces using IoU.
        
        Args:
            vehicle_boxes: Nx4 array of vehicle bounding boxes
            iou_threshold: Minimum IoU for matching
            
        Returns:
            Dict mapping space_id to occupancy info
        """
        occupancy = {}
        
        for space_id, space in enumerate(self.spaces):
            space_box = self._poly_to_bbox(space['polygon'])
            
            max_iou = 0
            best_match = False
            
            if len(vehicle_boxes) > 0:
                for vehicle_box in vehicle_boxes:
                    iou = self._compute_iou(space_box, vehicle_box)
                    if iou > max_iou:
                        max_iou = iou
                        best_match = iou > iou_threshold
            
            occupancy[space_id] = {
                'occupied': best_match,
                'iou': max_iou,
                'confidence': max_iou if best_match else 0.0
            }
        
        return occupancy
    
    @staticmethod
    def _compute_iou(box1: np.ndarray, box2: np.ndarray) -> float:
        """Compute IoU between two bounding boxes."""
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        
        intersection = max(0, x2 - x1) * max(0, y2 - y1)
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0
    
    @staticmethod
    def _poly_to_bbox(polygon: List[Tuple[float, float]]) -> np.ndarray:
        """Convert polygon to bounding box [x1, y1, x2, y2]."""
        x_coords = [p[0] for p in polygon]
        y_coords = [p[1] for p in polygon]
        return np.array([min(x_coords), min(y_coords), 
                        max(x_coords), max(y_coords)])

