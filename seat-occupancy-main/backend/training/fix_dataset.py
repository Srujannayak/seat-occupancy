
import os
import shutil
import random
from pathlib import Path

def setup_dataset(dataset_dir):
    print(f"Setting up dataset in {dataset_dir}...")
    dataset_path = Path(dataset_dir)
    train_images = dataset_path / 'train' / 'images'
    train_labels = dataset_path / 'train' / 'labels'
    
    valid_images = dataset_path / 'valid' / 'images'
    valid_labels = dataset_path / 'valid' / 'labels'
    
    # Create valid folders if they don't exist
    valid_images.mkdir(parents=True, exist_ok=True)
    valid_labels.mkdir(parents=True, exist_ok=True)
    
    # Get all images
    images = list(train_images.glob('*.jpg'))
    if not images:
        print("No images found in train/images!")
        return

    # Check if valid already has files
    if list(valid_images.glob('*.jpg')):
        print("Valid set already exists.")
    else:
        # Move 10% to valid
        num_to_move = max(1, len(images) // 10)
        to_move = random.sample(images, num_to_move)
        
        print(f"Moving {len(to_move)} files to valid set...")
        for img_path in to_move:
            # Move image
            shutil.move(str(img_path), str(valid_images / img_path.name))
            
            # Move label
            label_name = img_path.stem + '.txt'
            label_path = train_labels / label_name
            if label_path.exists():
                shutil.move(str(label_path), str(valid_labels / label_name))

    # Update data.yaml
    data_yaml = dataset_path / 'data.yaml'
    print("Updating data.yaml with path and relative directories...")
    
    # We'll write a clean data.yaml that satisfies train_model.py
    content = f"""
path: {dataset_path.absolute()}
train: train/images
val: valid/images
test: test/images

nc: 1
names:
  0: chair
"""
    with open(data_yaml, 'w') as f:
        f.write(content.strip())
    print("data.yaml updated.")

if __name__ == "__main__":
    setup_dataset('backend/training/My-First-Project-2')
