"""
Deploy Custom Model to Roboflow

This script uploads your trained YOLOv8 model weights to your Roboflow project.
Once uploaded, you can use Roboflow's hosted API and deployment tools.

Usage:
    python deploy_to_roboflow.py
"""

from roboflow import Roboflow
import os

def deploy_model():
    print("🚀 Deploying Trained Model to Roboflow")
    print("=" * 60)

    # 1. Configuration (Matches download_dataset.py)
    # WARNING: Ideally use environment variables for keys
    API_KEY = "hHoyNhKY0i77Pg8OU9KA"
    WORKSPACE = "seat-detection-uzg2l"
    PROJECT = "my-first-project-nnnqw"
    VERSION = 2  # The version you downloaded and trained on behavior
    
    # 2. Locate the model
    # We look for the custom_chair_model.pt (which is the best.pt copied)
    model_path = "custom_chair_model.pt"
    
    if not os.path.exists(model_path):
        # Fallback to the runs directory if custom_chair_model.pt doesn't exist
        possible_paths = [
            "runs/detect/roboflow_chair_detector/weights/best.pt",
            "runs/detect/train/weights/best.pt"
        ]
        found = False
        for p in possible_paths:
            if os.path.exists(p):
                model_path = p
                found = True
                break
        
        if not found:
            print("❌ Error: Could not find trained model (best.pt)!")
            print("   Please run training first: python train_roboflow.py")
            return

    print(f"📦 Model found at: {model_path}")
    print(f"🎯 Target: {WORKSPACE}/{PROJECT}/{VERSION}")
    print("=" * 60)
    print()

    try:
        # 3. Initialize Roboflow
        rf = Roboflow(api_key=API_KEY)
        project = rf.workspace(WORKSPACE).project(PROJECT)
        version = project.version(VERSION)
        
        # 4. Deploy
        print("⬆️  Uploading model weights (this may take a minute)...")
        # deploy() takes the model type ("yolov8") and path to weights
        version.deploy(model_type="yolov8", model_path=model_path)
        
        print()
        print("✅ Deployment Complete!")
        print("=" * 60)
        print(f"🔗 View your model: https://app.roboflow.com/{WORKSPACE}/{PROJECT}/{VERSION}")
        print()
        print("💡 How to use with Roboflow API:")
        print("   from roboflow import Roboflow")
        print(f"   rf = Roboflow(api_key='{API_KEY}')")
        print(f"   project = rf.workspace('{WORKSPACE}').project('{PROJECT}')")
        print(f"   model = project.version({VERSION}).model")
        print("   model.predict('image.jpg').save('prediction.jpg')")
        print()

    except Exception as e:
        print(f"❌ Deployment failed: {e}")
        print()
        print("Troubleshooting:")
        print("   - Verify your API key has write permissions")
        print("   - Ensure the project version exists")
        print("   - Check internet connection")

if __name__ == "__main__":
    deploy_model()
