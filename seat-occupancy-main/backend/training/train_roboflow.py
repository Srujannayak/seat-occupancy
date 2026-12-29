
from ultralytics import YOLO
import os
from pathlib import Path

def train_on_roboflow_dataset():

    print("🚀 Starting Training on Roboflow Dataset")
    print("=" * 60)
    
    if not os.path.exists("dataset_path.txt"):
        print("❌ Error: Dataset not found!")
        print()
        print("Please run first: python download_dataset.py")
        return
    
    with open("dataset_path.txt", "r") as f:
        dataset_path = f.read().strip()
    
    data_yaml = os.path.join(dataset_path, "data.yaml")
    
    if not os.path.exists(data_yaml):
        print(f"❌ Error: data.yaml not found at {data_yaml}")
        return
    
    print(f"📁 Dataset: {dataset_path}")
    print(f"📄 Config: {data_yaml}")
    print("=" * 60)
    print()
    
    print("📦 Loading YOLOv8n model...")
    model = YOLO("yolov8n.pt")
    print("✓ Model loaded")
    print()
    
    epochs = 100  # More epochs for better accuracy
    img_size = 640
    batch_size = 16
    
    print("⚙️  Training Configuration:")
    print(f"   Epochs: {epochs}")
    print(f"   Image size: {img_size}")
    print(f"   Batch size: {batch_size}")
    print()
    
    print("🎯 Starting training...")
    print("   This will take 30 minutes to 2 hours")
    print("   Training will auto-save best model")
    print("   Press Ctrl+C to stop (progress will be saved)")
    print()
    
    try:
        # Train the model
        results = model.train(
            data=data_yaml,
            epochs=epochs,
            imgsz=img_size,
            batch=batch_size,
            name="roboflow_chair_detector",
            patience=15,  # Early stopping
            save=True,
            plots=True,
            device='cpu',  # Force CPU training
            verbose=True,
        )
        
        print()
        print("✅ Training Complete!")
        print()
        print("📊 Results:")
        print(f"   Best model: runs/detect/roboflow_chair_detector/weights/best.pt")
        print(f"   Last model: runs/detect/roboflow_chair_detector/weights/last.pt")
        print(f"   Training plots: runs/detect/roboflow_chair_detector/")
        print()
        print("📝 Next Steps:")
        print("   1. Review training plots")
        print("   2. Test model: python test_model.py --model runs/detect/roboflow_chair_detector/weights/best.pt --video path/to/video.mp4")
        print("   3. If results good, deploy model")
        print()
        
        # Copy best model to easy location
        import shutil
        best_model = "runs/detect/roboflow_chair_detector/weights/best.pt"
        if os.path.exists(best_model):
            shutil.copy(best_model, "custom_chair_model.pt")
            print("✓ Best model copied to: custom_chair_model.pt")
            print()
        
    except KeyboardInterrupt:
        print()
        print("⚠️  Training interrupted by user")
        print("   Progress has been saved")
        print("   You can resume or use the last checkpoint")
    except Exception as e:
        print(f"❌ Training error: {e}")
        print()
        print("Troubleshooting:")
        print("   - If out of memory: reduce batch size (--batch 8 or 4)")
        print("   - If GPU error: will automatically fallback to CPU")

if __name__ == "__main__":
    train_on_roboflow_dataset()
