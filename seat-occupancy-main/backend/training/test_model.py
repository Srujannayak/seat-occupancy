"""
Test Custom YOLO Model

Tests trained model on video to verify detection quality.

Usage:
    python test_model.py --model custom_chair_model.pt --video ../../path/to/video.mp4
"""

import cv2
import argparse
from ultralytics import YOLO
from pathlib import Path

def test_model(model_path, video_path, output_path=None):
    """
    Test custom model on video.
    
    Args:
        model_path: Path to trained model (.pt file)
        video_path: Path to test video
        output_path: Optional path to save annotated video
    """
    print(f"🔍 Testing model: {model_path}")
    print(f"📹 Video: {video_path}")
    print()
    
    # Load model
    model = YOLO(model_path)
    
    # Open video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"❌ Error: Could not open video")
        return
    
    # Get video properties
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Setup video writer if output specified
    writer = None
    if output_path:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        print(f"💾 Saving output to: {output_path}")
    
    print("🎬 Processing video...")
    print("   Press 'q' to quit")
    print()
    
    frame_count = 0
    total_detections = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Run detection
        results = model(frame, verbose=False)
        
        # Draw results
        annotated_frame = results[0].plot()
        
        # Count detections
        if results[0].boxes:
            detections = len(results[0].boxes)
            total_detections += detections
            
            if frame_count % 30 == 0:
                print(f"Frame {frame_count}: {detections} chairs detected")
        
        # Save frame
        if writer:
            writer.write(annotated_frame)
        
        # Display
        cv2.imshow('Custom Model Test', annotated_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
        
        frame_count += 1
    
    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()
    
    print()
    print("✅ Testing complete!")
    print(f"   Processed {frame_count} frames")
    print(f"   Average detections per frame: {total_detections / frame_count:.2f}")
    
    if output_path:
        print(f"   Output saved to: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test custom YOLO model")
    parser.add_argument("--model", required=True, help="Path to trained model (.pt)")
    parser.add_argument("--video", required=True, help="Path to test video")
    parser.add_argument("--output", help="Optional: Save annotated video")
    
    args = parser.parse_args()
    
    test_model(args.model, args.video, args.output)
