
from roboflow import Roboflow
import os
from pathlib import Path

def download_roboflow_dataset():

    print("📦 Downloading dataset from Roboflow...")
    print()
    
    rf = Roboflow(api_key="hHoyNhKY0i77Pg8OU9KA")
    project = rf.workspace("seat-detection-uzg2l").project("my-first-project-nnnqw")
    version = project.version(2)
    
    print("⬇️  Downloading dataset (this may take a few minutes)...")
    dataset = version.download("yolov8")
    
    print()
    print("✅ Dataset downloaded successfully!")
    print()
    print(f"📁 Dataset location: {dataset.location}")
    print()
    print("📊 Dataset structure:")
    print(f"   Training images: {dataset.location}/train/images/")
    print(f"   Training labels: {dataset.location}/train/labels/")
    print(f"   Validation images: {dataset.location}/valid/images/")
    print(f"   Validation labels: {dataset.location}/valid/labels/")
    print(f"   Dataset config: {dataset.location}/data.yaml")
    print()
    print("📝 Next steps:")
    print("   1. Review downloaded data")
    print("   2. Run training: python train_model.py --data <dataset.location>/data.yaml")
    print()
    
    return dataset.location

if __name__ == "__main__":
    try:
        dataset_path = download_roboflow_dataset()
        
        with open("dataset_path.txt", "w") as f:
            f.write(dataset_path)
        
        print(f"💾 Dataset path saved to dataset_path.txt")
        
    except Exception as e:
        print(f"❌ Error downloading dataset: {e}")
        print()
        print("Troubleshooting:")
        print("   1. Check internet connection")
        print("   2. Verify API key is correct")
        print("   3. Ensure Roboflow project exists")
        print("   4. Install roboflow: pip install roboflow")
