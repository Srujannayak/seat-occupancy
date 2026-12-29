import cv2
import os
import argparse
from pathlib import Path

def extract_frames(video_path, output_dir, interval=30, max_frames=200):3
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Open video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"❌ Error: Could not open video {video_path}")
        return
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"📹 Video Info:")
    print(f"   Total frames: {total_frames}")
    print(f"   FPS: {fps}")
    print(f"   Extracting every {interval} frames")
    print(f"   Max frames: {max_frames}")
    print()
    
    frame_count = 0
    extracted_count = 0
    
    while cap.isOpened() and extracted_count < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Extract frame at interval
        if frame_count % interval == 0:
            filename = f"frame_{extracted_count:04d}.jpg"
            filepath = output_path / filename
            cv2.imwrite(str(filepath), frame)
            extracted_count += 1
            
            if extracted_count % 10 == 0:
                print(f"✓ Extracted {extracted_count} frames...")
        
        frame_count += 1
    
    cap.release()
    
    print()
    print(f"✅ Extraction complete!")
    print(f"   Extracted {extracted_count} frames to {output_dir}")
    print()
    print("📝 Next steps:")
    print("   1. Review extracted frames")
    print("   2. Annotate chairs using Roboflow or LabelImg")
    print("   3. Run training script")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract frames from video for YOLO training")
    parser.add_argument("--video", required=True, help="Path to input video")
    parser.add_argument("--output", default="training_data/images", help="Output directory")
    parser.add_argument("--interval", type=int, default=30, help="Extract every Nth frame")
    parser.add_argument("--max_frames", type=int, default=200, help="Maximum frames to extract")
    
    args = parser.parse_args()
    
    extract_frames(args.video, args.output, args.interval, args.max_frames)
