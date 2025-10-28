"""Redis cache service for high-frequency reads."""
import json
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class CacheService:
    """
    Simple in-memory cache for development.
    In production, replace with Redis.
    """
    
    def __init__(self):
        self.cache = {}
    
    async def set_lot_state(self, lot_id: str, state: dict, ttl: int = 60):
        """
        Cache parking lot state.
        
        Args:
            lot_id: Parking lot identifier
            state: Lot state dictionary
            ttl: Time to live in seconds (ignored in memory implementation)
        """
        key = f"lot:{lot_id}:state"
        self.cache[key] = json.dumps(state)
        logger.debug(f"Cached state for lot {lot_id}")
    
    async def get_lot_state(self, lot_id: str) -> Optional[dict]:
        """
        Retrieve cached lot state.
        
        Args:
            lot_id: Parking lot identifier
            
        Returns:
            Cached state or None
        """
        key = f"lot:{lot_id}:state"
        data = self.cache.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def update_space(self, lot_id: str, space_id: int, 
                          occupied: bool, confidence: float):
        """
        Update single space in cache.
        
        Args:
            lot_id: Parking lot identifier
            space_id: Space identifier
            occupied: Occupancy status
            confidence: Detection confidence
        """
        key = f"lot:{lot_id}:space:{space_id}"
        self.cache[key] = json.dumps({
            'occupied': occupied,
            'confidence': confidence
        })
    
    async def clear(self):
        """Clear all cache."""
        self.cache.clear()
        logger.info("Cache cleared")


# Global cache instance
cache_service = CacheService()

