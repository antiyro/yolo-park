"""Pydantic schemas for API data validation."""
from pydantic import BaseModel, Field
from typing import List, Tuple, Optional
from datetime import datetime


class ParkingSpace(BaseModel):
    """Individual parking space definition."""
    id: int
    lot_id: str
    polygon: List[Tuple[float, float]]  # Ground coordinates
    type: str = "standard"  # standard, handicapped, ev_charging
    occupied: bool = False
    confidence: float = 0.0
    last_updated: Optional[datetime] = None
    vehicle_id: Optional[int] = None  # Tracking ID if occupied
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "lot_id": "lot_001",
                "polygon": [[0.0, 0.0], [2.5, 0.0], [2.5, 5.0], [0.0, 5.0]],
                "type": "standard",
                "occupied": False,
                "confidence": 0.0
            }
        }


class ParkingLot(BaseModel):
    """Complete parking lot definition."""
    id: str
    name: str
    location: Tuple[float, float]  # GPS coordinates
    spaces: List[ParkingSpace]
    camera_source: str  # Video file or RTSP URL
    homography_matrix: Optional[List[List[float]]] = None  # 3x3 transformation
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "lot_001",
                "name": "Main Parking Lot",
                "location": [48.8566, 2.3522],
                "spaces": [],
                "camera_source": "/mock-data/sample_video.mp4"
            }
        }


class OccupancyUpdate(BaseModel):
    """Real-time occupancy update message."""
    type: str = "parking_update"
    lot_id: str
    space_id: int
    occupied: bool
    confidence: float
    timestamp: datetime = Field(default_factory=datetime.now)


class ParkingLotState(BaseModel):
    """Complete parking lot state snapshot."""
    lot_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    total_spaces: int
    occupied_count: int
    available_count: int
    spaces: List[dict]


class ParkingLotSummary(BaseModel):
    """Summary information about a parking lot."""
    id: str
    name: str
    total_spaces: int
    available: int
    occupied: int
    timestamp: Optional[datetime] = None

