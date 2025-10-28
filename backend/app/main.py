"""Main FastAPI application for parking detection system."""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncio
import logging
import time
import numpy as np
from datetime import datetime
from typing import Dict

from app.config import settings
from app.schemas import ParkingLotSummary, ParkingLotState
from app.services.connection_manager import ConnectionManager
from app.services.video_processor import ThreadedVideoCapture, PerformanceMonitor
from app.services.database import db_service
from app.services.cache import cache_service
from app.models.parking_detector import ParkingSpaceDetector
from app.models.tracker import ByteTracker
from app.models.occupancy import OccupancyDetector

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    debug=settings.DEBUG
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
websocket_manager = ConnectionManager()
active_lots: Dict[str, dict] = {}
processing_tasks: Dict[str, asyncio.Task] = {}


async def process_parking_lot(lot_config: dict):
    """
    Main processing loop for a parking lot.
    
    Args:
        lot_config: Parking lot configuration dictionary
    """
    lot_id = lot_config['id']
    video_source = lot_config['camera_source']
    spaces = lot_config['spaces']
    
    logger.info(f"Starting processing for lot {lot_id}")
    
    try:
        # Initialize detection pipeline
        detector = ParkingSpaceDetector(
            model_path=settings.YOLO_MODEL_PATH,
            parking_spaces=spaces,
            conf_threshold=settings.YOLO_CONF_THRESHOLD,
            iou_threshold=settings.YOLO_IOU_THRESHOLD
        )
        
        tracker = ByteTracker(
            track_thresh=settings.TRACK_THRESH,
            match_thresh=settings.MATCH_THRESH,
            max_time_lost=settings.MAX_TIME_LOST
        )
        
        occupancy = OccupancyDetector(
            parking_spaces=spaces,
            alpha=settings.OCCUPANCY_ALPHA,
            hysteresis=(settings.OCCUPANCY_LOW_THRESH, settings.OCCUPANCY_HIGH_THRESH),
            cooldown=settings.OCCUPANCY_COOLDOWN
        )
        
        # Start video capture
        capture = ThreadedVideoCapture(video_source, queue_size=settings.FRAME_QUEUE_SIZE)
        capture.start()
        
        # Performance monitoring
        monitor = PerformanceMonitor()
        frame_id = 0
        last_broadcast = time.time()
        last_log = time.time()
        
        logger.info(f"Processing started for lot {lot_id}")
        
        while capture.is_running():
            start_total = time.time()
            
            # Read frame
            frame = capture.read()
            if frame is None:
                await asyncio.sleep(0.1)
                continue
            
            frame_id += 1
            
            # Detection
            start = time.time()
            vehicles, confs = detector.detect(frame)
            monitor.record('inference', time.time() - start)
            
            # Tracking
            start = time.time()
            if len(vehicles) > 0:
                tracks = tracker.update(np.column_stack([vehicles, confs]))
            else:
                tracks = tracker.update(np.array([]))
            monitor.record('tracking', time.time() - start)
            
            # Occupancy detection
            start = time.time()
            raw_occupancy = detector.compute_occupancy(vehicles)
            current_occupancy = occupancy.update(raw_occupancy, frame_id)
            monitor.record('occupancy', time.time() - start)
            
            monitor.record('total', time.time() - start_total)
            
            # Update global state
            spaces_state = []
            for space_id, state in current_occupancy.items():
                space_def = spaces[space_id]
                spaces_state.append({
                    'id': space_id,
                    'occupied': state['occupied'],
                    'confidence': state['confidence'],
                    'x': space_def['position'][0],
                    'z': space_def['position'][1],
                    'type': space_def.get('type', 'standard')
                })
            
            active_lots[lot_id] = {
                'id': lot_id,
                'name': lot_config['name'],
                'spaces': spaces_state,
                'timestamp': datetime.now().isoformat(),
                'frame_id': frame_id
            }
            
            # Update database
            for space_id, state in current_occupancy.items():
                await db_service.update_occupancy(
                    lot_id, space_id, state['occupied'], state['confidence']
                )
            
            # Broadcast updates (throttled to reduce bandwidth)
            current_time = time.time()
            if current_time - last_broadcast >= (1.0 / settings.BROADCAST_HZ):
                await websocket_manager.broadcast(lot_id, {
                    'type': 'parking_full_state',
                    'data': active_lots[lot_id]
                })
                last_broadcast = current_time
            
            # Log performance stats
            if current_time - last_log >= 5.0:
                stats = monitor.get_stats()
                fps = monitor.get_fps()
                logger.info(
                    f"Lot {lot_id} - FPS: {fps:.1f} | "
                    f"Inference: {stats['inference']['mean']*1000:.1f}ms | "
                    f"Tracking: {stats['tracking']['mean']*1000:.1f}ms | "
                    f"Occupancy: {stats['occupancy']['mean']*1000:.1f}ms | "
                    f"Total: {stats['total']['mean']*1000:.1f}ms"
                )
                last_log = current_time
            
            # Maintain target FPS
            await asyncio.sleep(max(0, 1.0/settings.TARGET_FPS - (time.time() - start_total)))
    
    except Exception as e:
        logger.error(f"Error processing lot {lot_id}: {e}", exc_info=True)
    
    finally:
        if 'capture' in locals():
            capture.stop()
        logger.info(f"Processing stopped for lot {lot_id}")


@app.on_event("startup")
async def startup_event():
    """Initialize parking lot processing on startup."""
    logger.info("Starting parking detection system...")
    
    # Load parking lot configuration
    config = await db_service.load_parking_lot('/mock-data/parking_lot_config.json')
    
    if config:
        # Start processing task for this lot
        lot_id = config['id']
        task = asyncio.create_task(process_parking_lot(config))
        processing_tasks[lot_id] = task
        logger.info(f"Started processing task for lot {lot_id}")
    else:
        logger.warning("No parking lot configuration loaded")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    logger.info("Shutting down parking detection system...")
    
    # Cancel all processing tasks
    for lot_id, task in processing_tasks.items():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        logger.info(f"Stopped processing for lot {lot_id}")


@app.websocket("/ws/{lot_id}")
async def websocket_endpoint(websocket: WebSocket, lot_id: str):
    """
    WebSocket endpoint for real-time parking updates.
    
    Args:
        lot_id: Parking lot identifier
    """
    await websocket_manager.connect(websocket, lot_id)
    
    try:
        # Send initial state
        if lot_id in active_lots:
            await websocket_manager.send_personal_message(
                {
                    'type': 'initial_state',
                    'data': active_lots[lot_id]
                },
                websocket
            )
        
        # Keep connection alive and handle client messages
        while True:
            data = await websocket.receive_text()
            logger.debug(f"Received from client: {data}")
            # Handle client requests if needed
            
    except WebSocketDisconnect:
        await websocket_manager.disconnect(websocket, lot_id)
        logger.info(f"Client disconnected from lot {lot_id}")


@app.get("/api/lots", response_model=list[ParkingLotSummary])
async def list_parking_lots():
    """List all active parking lots with summary statistics."""
    summaries = []
    
    for lot_id, lot_data in active_lots.items():
        spaces = lot_data.get('spaces', [])
        summaries.append(ParkingLotSummary(
            id=lot_id,
            name=lot_data.get('name', lot_id),
            total_spaces=len(spaces),
            occupied=sum(1 for s in spaces if s.get('occupied', False)),
            available=sum(1 for s in spaces if not s.get('occupied', False)),
            timestamp=datetime.fromisoformat(lot_data['timestamp']) if 'timestamp' in lot_data else None
        ))
    
    return summaries


@app.get("/api/lots/{lot_id}", response_model=ParkingLotState)
async def get_parking_lot(lot_id: str):
    """
    Get detailed state for a specific parking lot.
    
    Args:
        lot_id: Parking lot identifier
    """
    if lot_id not in active_lots:
        raise HTTPException(status_code=404, detail="Parking lot not found")
    
    lot_data = active_lots[lot_id]
    spaces = lot_data.get('spaces', [])
    
    return ParkingLotState(
        lot_id=lot_id,
        timestamp=datetime.fromisoformat(lot_data['timestamp']),
        total_spaces=len(spaces),
        occupied_count=sum(1 for s in spaces if s.get('occupied', False)),
        available_count=sum(1 for s in spaces if not s.get('occupied', False)),
        spaces=spaces
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "active_lots": len(active_lots),
        "processing_tasks": len(processing_tasks)
    }


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "title": settings.API_TITLE,
        "version": settings.API_VERSION,
        "docs": "/docs",
        "health": "/health"
    }

