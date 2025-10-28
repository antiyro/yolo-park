"""Database service for parking lot management."""
from typing import List, Dict, Optional
import json
import logging

logger = logging.getLogger(__name__)


class DatabaseService:
    """
    Simple database service for development.
    In production, replace with SQLAlchemy + PostgreSQL.
    """
    
    def __init__(self):
        self.parking_lots: Dict[str, dict] = {}
        self.occupancy_state: Dict[str, Dict[int, dict]] = {}
    
    async def load_parking_lot(self, config_path: str) -> Optional[dict]:
        """
        Load parking lot configuration from JSON file.
        
        Args:
            config_path: Path to JSON configuration file
            
        Returns:
            Parking lot configuration dict or None
        """
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            lot_id = config['id']
            self.parking_lots[lot_id] = config
            
            # Initialize occupancy state
            self.occupancy_state[lot_id] = {
                i: {'occupied': False, 'confidence': 0.0}
                for i in range(len(config['spaces']))
            }
            
            logger.info(f"Loaded parking lot {lot_id} with {len(config['spaces'])} spaces")
            return config
        
        except Exception as e:
            logger.error(f"Failed to load parking lot config: {e}")
            return None
    
    async def get_all_lots(self) -> List[dict]:
        """Get all parking lots."""
        return list(self.parking_lots.values())
    
    async def get_lot(self, lot_id: str) -> Optional[dict]:
        """Get specific parking lot."""
        return self.parking_lots.get(lot_id)
    
    async def update_occupancy(self, lot_id: str, space_id: int, 
                              occupied: bool, confidence: float):
        """
        Update occupancy state for a parking space.
        
        Args:
            lot_id: Parking lot identifier
            space_id: Space identifier
            occupied: Occupancy status
            confidence: Detection confidence
        """
        if lot_id not in self.occupancy_state:
            self.occupancy_state[lot_id] = {}
        
        self.occupancy_state[lot_id][space_id] = {
            'occupied': occupied,
            'confidence': confidence
        }
    
    async def get_lot_occupancy(self, lot_id: str) -> Optional[Dict[int, dict]]:
        """Get current occupancy for all spaces in a lot."""
        return self.occupancy_state.get(lot_id)
    
    async def get_lot_summary(self, lot_id: str) -> Optional[dict]:
        """Get summary statistics for a parking lot."""
        if lot_id not in self.parking_lots:
            return None
        
        lot = self.parking_lots[lot_id]
        occupancy = self.occupancy_state.get(lot_id, {})
        
        total = len(lot['spaces'])
        occupied = sum(1 for state in occupancy.values() if state.get('occupied', False))
        available = total - occupied
        
        return {
            'id': lot_id,
            'name': lot['name'],
            'total_spaces': total,
            'occupied': occupied,
            'available': available
        }


# Global database instance
db_service = DatabaseService()

