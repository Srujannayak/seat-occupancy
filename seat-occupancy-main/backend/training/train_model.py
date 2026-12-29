import argparse
from ultralytics import YOLO
from pathlib import Path

def train_custom_model(data_yaml, epochs=50, img_size=640, batch_size=16):

    print("🚀 Starting YOLO Custom Training")
    print("=" * 50)
    print(f"Dataset: {data_yaml}")
    print(f"Epochs: {epochs}")
    print(f"Image size: {img_size}")
    print(f"Batch size: {batch_size}")
    print("=" * 50)
    print()
    
    # Load pre-trained YOLOv8 model (we'll fine-tune it)
    print("📦 Loading pre-trained YOLOv8n model...")
    model = YOLO("yolov8n.pt")  # Start with nano model (fastest)
    
    print("✓ Model loaded")
    print()
    
    # Train the model
    print("🎯 Starting training...")
    print("   This may take 30 minutes to 2 hours depending on your hardware")
    print("   Press Ctrl+C to stop early (model will be saved)")
    print()
    
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=img_size,
        batch=batch_size,
        name="custom_chair_detector",
        patience=10,  # Early stopping if no improvement
        save=True,
        plots=True,  # Generate training plots
        device='cpu',  # Force CPU training
    )
    
    print()
    print("✅ Training complete!")
    print()
    print("📊 Results:")
    print(f"   Best model saved to: runs/detect/custom_chair_detector/weights/best.pt")
    print(f"   Training plots: runs/detect/custom_chair_detector/")
    print()
    print("📝 Next steps:")
    print("   1. Review training plots to check performance")
    print("   2. Test model: python test_model.py")
    print("   3. Deploy: Copy best.pt to backend/training/custom_chair_model.pt")
    print("   4. Update engine.py to use custom model")

def validate_dataset(data_yaml):
    """Check if dataset is properly formatted"""
    import yaml
    
    data_path = Path(data_yaml)
    if not data_path.exists():
        print(f"❌ Error: {data_yaml} not found")
        print()
        print("Please create dataset.yaml with:")
        print("""
path: ../training_data
train: images/train
val: images/val

names:
  0: chair
        """)
        return False
    
    with open(data_yaml, 'r') as f:
        config = yaml.safe_load(f)
    
    # Check required fields
    if 'path' not in config or 'train' not in config or 'val' not in config:
        print("❌ Error: dataset.yaml missing required fields")
        return False
    
    print("✓ Dataset configuration valid")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train custom YOLO model")
    parser.add_argument("--data", default="dataset.yaml", help="Path to dataset.yaml")
    parser.add_argument("--epochs", type=int, default=50, help="Number of epochs")
    parser.add_argument("--img", type=int, default=640, help="Image size")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    
    args = parser.parse_args()
    
    # Validate dataset before training
    if validate_dataset(args.data):
        train_custom_model(args.data, args.epochs, args.img, args.batch)
