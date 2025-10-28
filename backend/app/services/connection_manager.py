"""WebSocket connection manager."""
from fastapi import WebSocket
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        # Map lot_id to list of active connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, lot_id: str):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        
        if lot_id not in self.active_connections:
            self.active_connections[lot_id] = []
        
        self.active_connections[lot_id].append(websocket)
        logger.info(f"Client connected to lot {lot_id}. Total: {len(self.active_connections[lot_id])}")
    
    async def disconnect(self, websocket: WebSocket, lot_id: str):
        """Remove a WebSocket connection."""
        if lot_id in self.active_connections:
            if websocket in self.active_connections[lot_id]:
                self.active_connections[lot_id].remove(websocket)
                logger.info(f"Client disconnected from lot {lot_id}. Total: {len(self.active_connections[lot_id])}")
            
            # Clean up empty lists
            if len(self.active_connections[lot_id]) == 0:
                del self.active_connections[lot_id]
    
    async def broadcast(self, lot_id: str, message: dict):
        """
        Broadcast message to all clients connected to a specific lot.
        
        Args:
            lot_id: Parking lot identifier
            message: JSON-serializable message
        """
        if lot_id not in self.active_connections:
            return
        
        disconnected = []
        for connection in self.active_connections[lot_id]:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            await self.disconnect(conn, lot_id)
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific client."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")

