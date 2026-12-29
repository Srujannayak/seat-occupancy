"""
Quick Detection Test Script

Tests chair and person detection on a single frame to diagnose issues.
Shows all detections with confidence scores to help tune thresholds.

Usage:
    python test_detection.py path/to/video.mp4
    python test_detection.py 0  # For webcam
"""

import cv2
import sys
import os
from ultralytics import YOLO
import numpy as np

def test_detection(video_source):
    print("=" * 60)
    print("DETECTION DIAGNOSTICS")
    print("=" * 60)
    print()
    
    # Load models
    print("📦 Loading models...")
    custom_path = "training/custom_chair_model.pt"
    
    if os.path.exists(custom_path):
        chair_model = YOLO(custom_path)
        print(f"✓ Loaded custom model: {custom_path}")
        print(f"  Model classes: {chair_model.names}")
        is_custom = True
    else:
        try:
            chair_model = YOLO("yolo11m.pt")
            print("✓ Loaded YOLO11m (Medium) COCO model - Better accuracy!")
            is_custom = False
        except:
            try:
                chair_model = YOLO("yolo11n.pt")
                print("✓ Loaded YOLO11n (Nano) COCO model")
                is_custom = False
            except:
                chair_model = YOLO("yolov8n.pt")
                print("✓ Loaded YOLOv8 COCO model")
                is_custom = False
        print(f"  COCO classes: chair=56, couch=57, dining_table=60")
    
    try:
        person_model = YOLO("yolo11n-pose.pt")
        print("✓ Loaded YOLO11 Pose model")
    except:
        person_model = YOLO("yolov8n-pose.pt")
        print("✓ Loaded YOLOv8 Pose model")
    
    print()
    
    # Open video
    print(f"📹 Opening video source: {video_source}")
    cap = cv2.VideoCapture(video_source if video_source != '0' else 0)
    
    if not cap.isOpened():
        print("❌ Failed to open video source!")
        return
    
    ret, frame = cap.read()
    if not ret:
        print("❌ Failed to read frame!")
        return
    
    print(f"✓ Got frame: {frame.shape}")
    frame = cv2.resize(frame, (1280, 720))
    print(f"✓ Resized to: {frame.shape}")
    print()
    
    # Test chair detection with different thresholds
    print("🪑 TESTING CHAIR DETECTION")
    print("-" * 60)
    
    for conf_threshold in [0.1, 0.25, 0.35, 0.5]:
        if is_custom:
            results = chair_model.predict(frame, conf=conf_threshold, device='cpu', classes=[0], 
                                        augment=True, verbose=False)
        else:
            results = chair_model.predict(frame, conf=conf_threshold, device='cpu', 
                                        classes=[56, 57, 60], augment=True, verbose=False)
        
        num_detections = len(results[0].boxes) if results and results[0].boxes else 0
        print(f"Confidence {conf_threshold:.2f}: {num_detections} chairs detected")
        
        if num_detections > 0 and conf_threshold == 0.1:
            print("  Detections:")
            for i, box in enumerate(results[0].boxes[:5]):  # Show first 5
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                cls_name = chair_model.names.get(cls_id, f"class_{cls_id}")
                print(f"    #{i+1}: {cls_name} (conf={conf:.3f})")
    
    print()
    
    # Test person detection
    print("👤 TESTING PERSON DETECTION")
    print("-" * 60)
    
    for conf_threshold in [0.1, 0.3, 0.5]:
        results = person_model.track(frame, conf=conf_threshold, device='cpu', classes=[0], verbose=False, persist=False)
        num_detections = len(results[0].boxes) if results and results[0].boxes else 0
        print(f"Confidence {conf_threshold:.2f}: {num_detections} people detected")
        
        if num_detections > 0 and conf_threshold == 0.1:
            print("  Detections:")
            for i, box in enumerate(results[0].boxes[:5]):
                conf = float(box.conf[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                print(f"    #{i+1}: Person (conf={conf:.3f}, bbox=[{x1},{y1},{x2},{y2}])")
    
    print()
    print("=" * 60)
    print("RECOMMENDATIONS:")
    print("=" * 60)
    
    # Analyze results
    chair_results_high = chair_model.predict(frame, conf=0.25, device='cpu', augment=True,
                                             classes=[0] if is_custom else [56, 57, 60], verbose=False)
    chair_results_low = chair_model.predict(frame, conf=0.1, device='cpu', augment=True,
                                            classes=[0] if is_custom else [56, 57, 60], verbose=False)
    
    num_chairs_high = len(chair_results_high[0].boxes) if chair_results_high[0].boxes else 0
    num_chairs_low = len(chair_results_low[0].boxes) if chair_results_low[0].boxes else 0
    
    person_results = person_model.track(frame, conf=0.25, device='cpu', classes=[0], verbose=False, persist=False)
    num_people = len(person_results[0].boxes) if person_results[0].boxes else 0
    
    if num_chairs_low == 0:
        print("❌ No chairs detected even at low confidence (0.1)")
        print("   → Check if custom model was trained correctly")
        print("   → Try re-annotating your dataset")
        print("   → Verify video shows clear chairs")
    elif num_chairs_high == 0 and num_chairs_low > 0:
        print(f"⚠️  Chairs detected at low confidence but not at 0.25")
        print(f"   → Lower CONF_CHAIR from 0.25 to 0.15 in engine.py (line 24)")
    else:
        print(f"✅ Chair detection working ({num_chairs_high} chairs at conf=0.25)")
    
    if num_people == 0:
        print("❌ No people detected at confidence 0.25")
        print("   → Lower CONF_PERSON from 0.25 to 0.15 in engine.py (line 23)")
        print("   → Check if people are clearly visible in frame")
    else:
        print(f"✅ Person detection working ({num_people} people at conf=0.25)")
    
    print()
    cap.release()
    print("✓ Test complete!")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_detection.py <video_path_or_camera_index>")
        print("Example: python test_detection.py test_video.mp4")
        print("Example: python test_detection.py 0")
        sys.exit(1)
    
    test_detection(sys.argv[1])
