"""Generate mock data for parking detection system."""
import cv2
import numpy as np
import json
from pathlib import Path

# Configuration
VIDEO_WIDTH = 1280
VIDEO_HEIGHT = 720
FPS = 30
DURATION_SECONDS = 60
OUTPUT_VIDEO = Path(__file__).parent / "sample_video.mp4"
OUTPUT_CONFIG = Path(__file__).parent / "parking_lot_config.json"

# Parking lot configuration
ROWS = 5
COLS = 10
SPACE_WIDTH = 80  # pixels
SPACE_HEIGHT = 120  # pixels
SPACE_MARGIN = 10  # pixels
START_X = 200
START_Y = 150


def create_parking_lot_config():
    """Create parking lot configuration with space definitions."""
    spaces = []
    
    for row in range(ROWS):
        for col in range(COLS):
            space_id = row * COLS + col
            
            # Calculate pixel position in video
            pixel_x = START_X + col * (SPACE_WIDTH + SPACE_MARGIN)
            pixel_y = START_Y + row * (SPACE_HEIGHT + SPACE_MARGIN)
            
            # Convert to 3D ground coordinates (for visualization)
            # Map pixels to meters: assume parking lot is 50m x 30m
            ground_x = (col - COLS/2) * 2.75  # 2.5m space + 0.25m margin
            ground_z = (row - ROWS/2) * 5.25  # 5m space + 0.25m margin
            
            # Define parking space polygon (in pixel coordinates for detection)
            polygon = [
                [pixel_x, pixel_y],
                [pixel_x + SPACE_WIDTH, pixel_y],
                [pixel_x + SPACE_WIDTH, pixel_y + SPACE_HEIGHT],
                [pixel_x, pixel_y + SPACE_HEIGHT]
            ]
            
            spaces.append({
                "id": space_id,
                "pixel_polygon": polygon,
                "polygon": polygon,  # For detection
                "position": [ground_x, ground_z],  # For 3D visualization
                "type": "handicapped" if space_id < 3 else "standard"
            })
    
    config = {
        "id": "lot_001",
        "name": "Main Parking Lot",
        "location": [48.8566, 2.3522],
        "camera_source": "/mock-data/sample_video.mp4",
        "spaces": spaces
    }
    
    return config


def draw_parking_space(frame, space, occupied=False, car_color=None):
    """Draw a parking space on the frame."""
    polygon = np.array(space['pixel_polygon'], dtype=np.int32)
    
    # Draw parking space lines
    cv2.polylines(frame, [polygon], isClosed=True, color=(255, 255, 255), thickness=2)
    
    # Draw space number
    center_x = int(np.mean([p[0] for p in polygon]))
    center_y = int(np.mean([p[1] for p in polygon]))
    cv2.putText(frame, str(space['id']), (center_x - 10, center_y), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    
    # Draw car if occupied
    if occupied:
        if car_color is None:
            car_color = tuple(np.random.randint(100, 255, 3).tolist())
        
        # Draw a simple car rectangle
        x, y = polygon[0]
        w = polygon[1][0] - polygon[0][0]
        h = polygon[2][1] - polygon[1][1]
        
        # Car is slightly smaller than space
        car_margin = 8
        car_rect = [
            x + car_margin,
            y + car_margin,
            w - 2*car_margin,
            h - 2*car_margin
        ]
        
        cv2.rectangle(frame, 
                     (car_rect[0], car_rect[1]),
                     (car_rect[0] + car_rect[2], car_rect[1] + car_rect[3]),
                     car_color, -1)
        
        # Add some car details (windows, etc.)
        window_margin = 15
        cv2.rectangle(frame,
                     (car_rect[0] + window_margin, car_rect[1] + window_margin),
                     (car_rect[0] + car_rect[2] - window_margin, 
                      car_rect[1] + car_rect[3]//2),
                     (50, 50, 100), -1)


def generate_mock_video(config):
    """Generate a mock video with cars moving in and out of parking spaces."""
    print(f"Generating mock video: {OUTPUT_VIDEO}")
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(OUTPUT_VIDEO), fourcc, FPS, (VIDEO_WIDTH, VIDEO_HEIGHT))
    
    total_frames = FPS * DURATION_SECONDS
    num_spaces = len(config['spaces'])
    
    # Track which spaces are occupied
    occupancy = {}
    car_colors = {}
    
    # Initialize some spaces as occupied
    for i in range(num_spaces):
        if np.random.random() < 0.3:  # 30% initially occupied
            occupancy[i] = True
            car_colors[i] = tuple(np.random.randint(80, 255, 3).tolist())
        else:
            occupancy[i] = False
    
    for frame_idx in range(total_frames):
        # Create background (asphalt texture)
        frame = np.ones((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8) * 60
        
        # Add some noise for texture
        noise = np.random.randint(-10, 10, (VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.int16)
        frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        
        # Randomly change occupancy (simulate cars arriving/leaving)
        if frame_idx % (FPS * 3) == 0:  # Every 3 seconds
            # Pick a random space to change
            space_to_change = np.random.randint(0, num_spaces)
            occupancy[space_to_change] = not occupancy[space_to_change]
            
            if occupancy[space_to_change]:
                # Car arrived - assign new color
                car_colors[space_to_change] = tuple(np.random.randint(80, 255, 3).tolist())
        
        # Draw all parking spaces
        for space in config['spaces']:
            space_id = space['id']
            is_occupied = occupancy.get(space_id, False)
            car_color = car_colors.get(space_id)
            draw_parking_space(frame, space, is_occupied, car_color)
        
        # Add title
        cv2.putText(frame, "YOLO Park - Mock Parking Lot", 
                   (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        # Add frame counter
        cv2.putText(frame, f"Frame: {frame_idx}/{total_frames}", 
                   (20, VIDEO_HEIGHT - 20), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.6, (200, 200, 200), 1)
        
        # Add occupancy stats
        occupied_count = sum(occupancy.values())
        cv2.putText(frame, f"Occupied: {occupied_count}/{num_spaces}", 
                   (VIDEO_WIDTH - 250, 40), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (100, 255, 100), 2)
        
        out.write(frame)
        
        if frame_idx % (FPS * 10) == 0:
            print(f"Progress: {frame_idx}/{total_frames} frames ({frame_idx*100//total_frames}%)")
    
    out.release()
    print(f"Video generated successfully: {OUTPUT_VIDEO}")


def main():
    """Main function to generate mock data."""
    print("=" * 60)
    print("YOLO Park - Mock Data Generator")
    print("=" * 60)
    
    # Create mock-data directory if it doesn't exist
    OUTPUT_VIDEO.parent.mkdir(exist_ok=True)
    
    # Generate parking lot configuration
    print("\n1. Generating parking lot configuration...")
    config = create_parking_lot_config()
    
    with open(OUTPUT_CONFIG, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"   ✓ Configuration saved: {OUTPUT_CONFIG}")
    print(f"   ✓ Total spaces: {len(config['spaces'])}")
    print(f"   ✓ Layout: {ROWS} rows x {COLS} columns")
    
    # Generate mock video
    print("\n2. Generating mock video...")
    print(f"   • Resolution: {VIDEO_WIDTH}x{VIDEO_HEIGHT}")
    print(f"   • FPS: {FPS}")
    print(f"   • Duration: {DURATION_SECONDS} seconds")
    generate_mock_video(config)
    
    print("\n" + "=" * 60)
    print("Mock data generation complete!")
    print("=" * 60)
    print(f"\nGenerated files:")
    print(f"  • {OUTPUT_CONFIG}")
    print(f"  • {OUTPUT_VIDEO}")
    print("\nYou can now start the backend to process this mock data.")


if __name__ == "__main__":
    main()

