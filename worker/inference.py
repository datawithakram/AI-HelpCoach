import os
import cv2
import numpy as np
import supervision as sv
import pandas as pd
import json
from tqdm import tqdm
from ultralytics import YOLO
from typing import List, Dict, Any, Iterator

from sports.annotators.soccer import draw_pitch, draw_points_on_pitch
from sports.common.ball import BallTracker, BallAnnotator
from sports.common.team import TeamClassifier
from sports.common.view import ViewTransformer
from sports.configs.soccer import SoccerPitchConfiguration

# Configuration and Paths
def get_model_path(model_name, alternative_names=[]):
    # Try multiple possible directories
    possible_dirs = [
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models'),
        os.path.join(os.getcwd(), 'models'),
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        os.getcwd()
    ]
    
    names_to_try = [model_name] + alternative_names
    
    for directory in possible_dirs:
        for name in names_to_try:
            path = os.path.join(directory, name)
            if os.path.exists(path):
                print(f"Found model {name} at {path}")
                return path
    
    # Fallback to just the name (might trigger download if ultralytics supports it)
    print(f"Warning: Model {model_name} not found in any expected directory. Falling back to default name.")
    return model_name

PLAYER_MODEL_PATH = get_model_path('football-player-detection.pt', ['detect_players.pt', 'players.pt'])
PITCH_MODEL_PATH = get_model_path('football-pitch-detection.pt', ['pose_field.pt', 'pitch.pt'])
BALL_MODEL_PATH = get_model_path('football-ball-detection.pt', ['detect_ball.pt', 'ball.pt'])

BALL_CLASS_ID = 0
GOALKEEPER_CLASS_ID = 1
PLAYER_CLASS_ID = 2
REFEREE_CLASS_ID = 3

STRIDE = 60
CONFIG = SoccerPitchConfiguration()
COLORS = ['#FF1493', '#00BFFF', '#FF6347', '#FFD700']

class SoccerAnalytics:
    def __init__(self, device='cpu'):
        print(f"Initializing SoccerAnalytics on {device}...")
        self.device = device
        try:
            print(f"Loading player model from {PLAYER_MODEL_PATH}...")
            self.player_model = YOLO(PLAYER_MODEL_PATH).to(device=device)
            print(f"Loading pitch model from {PITCH_MODEL_PATH}...")
            self.pitch_model = YOLO(PITCH_MODEL_PATH).to(device=device)
            print(f"Loading ball model from {BALL_MODEL_PATH}...")
            self.ball_model = YOLO(BALL_MODEL_PATH).to(device=device)
        except Exception as e:
            print(f"Error loading YOLO models: {e}")
            raise RuntimeError(f"Failed to load models. Ensure they exist in 'models/' directory. Error: {e}")
        
        self.tracker = sv.ByteTrack(minimum_consecutive_frames=3)
        self.ball_tracker = BallTracker(buffer_size=20)
        self.ball_annotator = BallAnnotator(radius=6, buffer_size=10)
        
        self.ellipse_annotator = sv.EllipseAnnotator(
            color=sv.ColorPalette.from_hex(COLORS),
            thickness=2
        )
        self.ellipse_label_annotator = sv.LabelAnnotator(
            color=sv.ColorPalette.from_hex(COLORS),
            text_color=sv.Color.from_hex('#FFFFFF'),
            text_padding=5,
            text_thickness=1,
            text_position=sv.Position.BOTTOM_CENTER,
        )
        print("SoccerAnalytics initialized successfully.")

    def get_crops(self, frame: np.ndarray, detections: sv.Detections) -> List[np.ndarray]:
        return [sv.crop_image(frame, xyxy) for xyxy in detections.xyxy]

    def resolve_goalkeepers_team_id(self, players: sv.Detections, players_team_id: np.array, goalkeepers: sv.Detections) -> np.ndarray:
        if len(goalkeepers) == 0:
            return np.array([])
        if len(players) == 0:
            return np.array([0] * len(goalkeepers))
            
        goalkeepers_xy = goalkeepers.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
        players_xy = players.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
        
        team_0_players = players_xy[players_team_id == 0]
        team_1_players = players_xy[players_team_id == 1]
        
        team_0_centroid = team_0_players.mean(axis=0) if len(team_0_players) > 0 else np.array([0, 0])
        team_1_centroid = team_1_players.mean(axis=0) if len(team_1_players) > 0 else np.array([0, 0])
        
        goalkeepers_team_id = []
        for goalkeeper_xy in goalkeepers_xy:
            dist_0 = np.linalg.norm(goalkeeper_xy - team_0_centroid)
            dist_1 = np.linalg.norm(goalkeeper_xy - team_1_centroid)
            goalkeepers_team_id.append(0 if dist_0 < dist_1 else 1)
        return np.array(goalkeepers_team_id)

    def process_video(self, source_path: str, target_path: str, output_data_path: str):
        # 1. Collect crops for team classification (first pass)
        frame_generator = sv.get_video_frames_generator(source_path=source_path, stride=STRIDE)
        crops = []
        for frame in tqdm(frame_generator, desc='collecting crops'):
            result = self.player_model(frame, imgsz=1280, verbose=False)[0]
            detections = sv.Detections.from_ultralytics(result)
            crops += self.get_crops(frame, detections[detections.class_id == PLAYER_CLASS_ID])

        team_classifier = TeamClassifier(device=self.device)
        if crops:
            team_classifier.fit(crops)

        # 2. Main processing loop (second pass)
        video_info = sv.VideoInfo.from_video_path(source_path)
        frame_generator = sv.get_video_frames_generator(source_path=source_path)
        
        all_detections_data = []
        
        with sv.VideoSink(target_path, video_info) as sink:
            for frame_idx, frame in enumerate(tqdm(frame_generator, desc='processing video', total=video_info.total_frames)):
                # Pitch detection
                pitch_result = self.pitch_model(frame, verbose=False)[0]
                keypoints = sv.KeyPoints.from_ultralytics(pitch_result)
                
                # Player detection and tracking
                player_result = self.player_model(frame, imgsz=1280, verbose=False)[0]
                detections = sv.Detections.from_ultralytics(player_result)
                
                # Ball detection
                ball_result = self.ball_model(frame, imgsz=640, verbose=False)[0]
                ball_detections = sv.Detections.from_ultralytics(ball_result)
                ball_detections = self.ball_tracker.update(ball_detections)

                detections = self.tracker.update_with_detections(detections)

                players = detections[detections.class_id == PLAYER_CLASS_ID]
                player_crops = self.get_crops(frame, players)
                players_team_id = team_classifier.predict(player_crops) if crops else np.array([0] * len(players))

                goalkeepers = detections[detections.class_id == GOALKEEPER_CLASS_ID]
                goalkeepers_team_id = self.resolve_goalkeepers_team_id(players, players_team_id, goalkeepers)

                referees = detections[detections.class_id == REFEREE_CLASS_ID]

                # Merge all for annotation
                merged_detections = sv.Detections.merge([players, goalkeepers, referees])
                color_lookup = np.array(
                    players_team_id.tolist() +
                    goalkeepers_team_id.tolist() +
                    [REFEREE_CLASS_ID] * len(referees)
                )
                
                # Current frame detections (for data scraping)
                current_frame_detections = []
                
                # Data Scraping for players
                for i in range(len(merged_detections)):
                    det_data = {
                        "frame": frame_idx,
                        "tracker_id": int(merged_detections.tracker_id[i]) if merged_detections.tracker_id is not None else None,
                        "class_id": int(merged_detections.class_id[i]),
                        "team_id": int(color_lookup[i]),
                        "bbox": merged_detections.xyxy[i].tolist(),
                        "confidence": float(merged_detections.confidence[i]) if merged_detections.confidence is not None else 1.0
                    }
                    current_frame_detections.append(det_data)
                
                # Data Scraping for ball
                for i in range(len(ball_detections)):
                    ball_data = {
                        "frame": frame_idx,
                        "tracker_id": None,
                        "class_id": BALL_CLASS_ID,
                        "team_id": -1, # No team for ball
                        "bbox": ball_detections.xyxy[i].tolist(),
                        "confidence": float(ball_detections.confidence[i]) if ball_detections.confidence is not None else 1.0
                    }
                    current_frame_detections.append(ball_data)

                # Annotation
                labels = [str(tracker_id) for tracker_id in merged_detections.tracker_id] if merged_detections.tracker_id is not None else []
                annotated_frame = frame.copy()
                annotated_frame = self.ellipse_annotator.annotate(
                    annotated_frame, merged_detections, custom_color_lookup=color_lookup)
                annotated_frame = self.ellipse_label_annotator.annotate(
                    annotated_frame, merged_detections, labels, custom_color_lookup=color_lookup)
                annotated_frame = self.ball_annotator.annotate(annotated_frame, ball_detections)

                # Radar logic (if keypoints are detected)
                if keypoints and len(keypoints.xy) > 0 and len(keypoints.xy[0]) > 0:
                    mask = (keypoints.xy[0][:, 0] > 1) & (keypoints.xy[0][:, 1] > 1)
                    if np.sum(mask) >= 4: # Need at least 4 points for perspective transform
                        transformer = ViewTransformer(
                            source=keypoints.xy[0][mask].astype(np.float32),
                            target=np.array(CONFIG.vertices)[mask].astype(np.float32)
                        )
                        
                        # Players and ball transformed coordinates
                        xy = merged_detections.get_anchors_coordinates(anchor=sv.Position.BOTTOM_CENTER)
                        transformed_xy = transformer.transform_points(points=xy)
                        
                        ball_xy = ball_detections.get_anchors_coordinates(anchor=sv.Position.BOTTOM_CENTER)
                        transformed_ball_xy = transformer.transform_points(points=ball_xy)
                        
                        # Add transformed coordinates to current frame data
                        for i in range(len(merged_detections)):
                            current_frame_detections[i]["pitch_coords"] = transformed_xy[i].tolist()
                        
                        for i in range(len(ball_detections)):
                            current_frame_detections[len(merged_detections) + i]["pitch_coords"] = transformed_ball_xy[i].tolist()

                        radar = self.render_radar(merged_detections, transformed_xy, color_lookup, transformed_ball_xy)
                        h, w, _ = frame.shape
                        radar = sv.resize_image(radar, (w // 4, h // 4))
                        radar_h, radar_w, _ = radar.shape
                        rect = sv.Rect(x=w - radar_w, y=h - radar_h, width=radar_w, height=radar_h)
                        annotated_frame = sv.draw_image(annotated_frame, radar, opacity=0.7, rect=rect)

                all_detections_data.extend(current_frame_detections)
                sink.write_frame(annotated_frame)
        
        # Save Data
        self.save_data(all_detections_data, output_data_path)

    def render_radar(self, detections, transformed_xy, color_lookup, transformed_ball_xy):
        radar = draw_pitch(config=CONFIG)
        for i in range(4): # 4 colors
            mask = color_lookup == i
            if np.any(mask):
                radar = draw_points_on_pitch(
                    config=CONFIG, xy=transformed_xy[mask],
                    face_color=sv.Color.from_hex(COLORS[i]), radius=20, pitch=radar)
        
        # Draw ball
        if len(transformed_ball_xy) > 0:
            radar = draw_points_on_pitch(
                config=CONFIG, xy=transformed_ball_xy,
                face_color=sv.Color.from_hex('#FFFFFF'), radius=15, pitch=radar)
            
        return radar

    def save_data(self, data, base_path):
        # JSON
        json_path = base_path + ".json"
        with open(json_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        # CSV
        df = pd.DataFrame(data)
        # Flatten pitch_coords if they exist
        if 'pitch_coords' in df.columns:
            coords = df['pitch_coords'].apply(lambda x: pd.Series(x) if isinstance(x, list) else pd.Series([None, None]))
            coords.columns = ['pitch_x', 'pitch_y']
            df = pd.concat([df.drop('pitch_coords', axis=1), coords], axis=1)
        
        # Flatten bbox
        bbox = df['bbox'].apply(lambda x: pd.Series(x))
        bbox.columns = ['x1', 'y1', 'x2', 'y2']
        df = pd.concat([df.drop('bbox', axis=1), bbox], axis=1)
        
        csv_path = base_path + ".csv"
        df.to_csv(csv_path, index=False)

def process_image(source_path: str, target_path: str, output_data_path: str, device='cpu'):
    analytics = SoccerAnalytics(device=device)
    frame = cv2.imread(source_path)
    
    # Simple one-pass for image
    pitch_result = analytics.pitch_model(frame, verbose=False)[0]
    keypoints = sv.KeyPoints.from_ultralytics(pitch_result)
    
    player_result = analytics.player_model(frame, imgsz=1280, verbose=False)[0]
    detections = sv.Detections.from_ultralytics(player_result)
    
    # Ball detection for image
    ball_result = analytics.ball_model(frame, imgsz=640, verbose=False)[0]
    ball_detections = sv.Detections.from_ultralytics(ball_result)
    
    # For images, we don't have tracking or multi-frame team classification easily 
    # unless we use the classifier on just this image's crops.
    crops = analytics.get_crops(frame, detections[detections.class_id == PLAYER_CLASS_ID])
    team_classifier = TeamClassifier(device=device)
    color_lookup = np.array([0] * len(detections))
    if crops:
        team_classifier.fit(crops)
        players = detections[detections.class_id == PLAYER_CLASS_ID]
        player_crops = analytics.get_crops(frame, players)
        players_team_id = team_classifier.predict(player_crops)
        
        goalkeepers = detections[detections.class_id == GOALKEEPER_CLASS_ID]
        goalkeepers_team_id = analytics.resolve_goalkeepers_team_id(players, players_team_id, goalkeepers)
        
        referees = detections[detections.class_id == REFEREE_CLASS_ID]
        
        color_lookup = np.array(
            players_team_id.tolist() +
            goalkeepers_team_id.tolist() +
            [REFEREE_CLASS_ID] * len(referees)
        )
        detections = sv.Detections.merge([players, goalkeepers, referees])

    annotated_frame = frame.copy()
    annotated_frame = analytics.ellipse_annotator.annotate(annotated_frame, detections, custom_color_lookup=color_lookup)
    annotated_frame = analytics.ball_annotator.annotate(annotated_frame, ball_detections)
    
    all_detections_data = []
    for i in range(len(detections)):
        det_data = {
            "frame": 0,
            "class_id": int(detections.class_id[i]),
            "team_id": int(color_lookup[i]),
            "bbox": detections.xyxy[i].tolist(),
            "confidence": float(detections.confidence[i]) if detections.confidence is not None else 1.0
        }
        all_detections_data.append(det_data)
    
    for i in range(len(ball_detections)):
        ball_data = {
            "frame": 0,
            "class_id": BALL_CLASS_ID,
            "team_id": -1,
            "bbox": ball_detections.xyxy[i].tolist(),
            "confidence": float(ball_detections.confidence[i]) if ball_detections.confidence is not None else 1.0
        }
        all_detections_data.append(ball_data)

    cv2.imwrite(target_path, annotated_frame)
    analytics.save_data(all_detections_data, output_data_path)
