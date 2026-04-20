import os
import glob
import cv2
import numpy as np
import supervision as sv
from tqdm import tqdm
from worker.inference import SoccerAnalytics, BALL_CLASS_ID

# Set paths
PARENT_DIR = r"C:\D\EDApp-Labeller\data\datasets\veo_frames_raw\ImagenesMediaCoach"
SOURCE_DIR = os.path.join(PARENT_DIR, "ImagenesMediaCoach")
IMAGES_OUT_DIR = os.path.join(PARENT_DIR, "images")
LABELS_OUT_DIR = os.path.join(PARENT_DIR, "labels")

os.makedirs(IMAGES_OUT_DIR, exist_ok=True)
os.makedirs(LABELS_OUT_DIR, exist_ok=True)

# Find all images
image_paths = []
for ext in ['*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG']:
    image_paths.extend(glob.glob(os.path.join(SOURCE_DIR, ext)))

print(f"Found {len(image_paths)} images to process.")

# Initialize the models
analytics = SoccerAnalytics(device='cuda' if cv2.cuda.getCudaEnabledDeviceCount() > 0 else 'cpu')

def xyxy_to_yolo(xyxy, img_width, img_height):
    x1, y1, x2, y2 = xyxy
    
    # Calculate center x, center y, width, height
    w = x2 - x1
    h = y2 - y1
    x_center = x1 + (w / 2)
    y_center = y1 + (h / 2)
    
    # Normalize by image dimensions
    x_center /= img_width
    y_center /= img_height
    w /= img_width
    h /= img_height
    
    # Ensure values are strictly between 0 and 1
    x_center = max(0, min(1, x_center))
    y_center = max(0, min(1, y_center))
    w = max(0, min(1, w))
    h = max(0, min(1, h))
    
    return x_center, y_center, w, h

for img_path in tqdm(image_paths, desc="Processing images"):
    filename = os.path.basename(img_path)
    base_name = os.path.splitext(filename)[0]
    
    frame = cv2.imread(img_path)
    if frame is None:
        print(f"Failed to read {img_path}")
        continue
        
    img_height, img_width = frame.shape[:2]
    
    # Run detections
    # Players, goalkeepers, referees
    player_result = analytics.player_model(frame, imgsz=1280, verbose=False)[0]
    player_detections = sv.Detections.from_ultralytics(player_result)
    
    # Ball
    ball_result = analytics.ball_model(frame, imgsz=640, verbose=False)[0]
    ball_detections = sv.Detections.from_ultralytics(ball_result)
    
    # Collect YOLO labels
    # Format: class_id x_center y_center width height
    labels_content = []
    
    # We will save the classes as they are detected by the model.
    # Player model classes
    for i in range(len(player_detections)):
        class_id = int(player_detections.class_id[i])
        # Map class IDs to align with inference.py constants if needed, 
        # or just use the model's output. inference.py assumes:
        # GOALKEEPER=1, PLAYER=2, REFEREE=3 for player model
        xyxy = player_detections.xyxy[i]
        x_c, y_c, w, h = xyxy_to_yolo(xyxy, img_width, img_height)
        labels_content.append(f"{class_id} {x_c:.6f} {y_c:.6f} {w:.6f} {h:.6f}")
        
    # Ball model class (BALL_CLASS_ID = 0)
    for i in range(len(ball_detections)):
        xyxy = ball_detections.xyxy[i]
        x_c, y_c, w, h = xyxy_to_yolo(xyxy, img_width, img_height)
        labels_content.append(f"{BALL_CLASS_ID} {x_c:.6f} {y_c:.6f} {w:.6f} {h:.6f}")
        
    # Write label file
    label_path = os.path.join(LABELS_OUT_DIR, f"{base_name}.txt")
    with open(label_path, "w") as f:
        f.write("\n".join(labels_content))
        
    # Copy the image to the images folder
    out_img_path = os.path.join(IMAGES_OUT_DIR, filename)
    cv2.imwrite(out_img_path, frame)
    
print("Batch processing complete!")
