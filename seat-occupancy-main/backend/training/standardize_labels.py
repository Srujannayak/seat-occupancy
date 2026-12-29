
import os
from pathlib import Path

def standardize_labels(dataset_dir):
    print(f"Standardizing labels in {dataset_dir}...")
    dataset_path = Path(dataset_dir)
    
    # Process train and valid labels
    for subset in ['train', 'valid']:
        labels_dir = dataset_path / subset / 'labels'
        if not labels_dir.exists():
            print(f"Skipping {subset} (not found)")
            continue
            
        print(f"Processing {subset} labels...")
        for label_file in labels_dir.glob('*.txt'):
            with open(label_file, 'r') as f:
                lines = f.readlines()
            
            new_lines = []
            for line in lines:
                parts = line.split()
                if parts:
                    # Set class index to 0
                    parts[0] = '0'
                    new_lines.append(' '.join(parts) + '\n')
            
            with open(label_file, 'w') as f:
                f.writelines(new_lines)
    
    # Update data.yaml
    data_yaml = dataset_path / 'data.yaml'
    if data_yaml.exists():
        print("Updating data.yaml...")
        with open(data_yaml, 'r') as f:
            lines = f.readlines()
        
        new_lines = []
        skip_names = False
        for line in lines:
            if line.startswith('names:'):
                new_lines.append('names:\n')
                new_lines.append('- chair\n')
                skip_names = True
            elif line.startswith('nc:'):
                new_lines.append('nc: 1\n')
            elif skip_names and (line.startswith('-') or line.strip() == ''):
                continue
            else:
                skip_names = False
                new_lines.append(line)
        
        with open(data_yaml, 'w') as f:
            f.writelines(new_lines)

if __name__ == "__main__":
    standardize_labels('backend/training/My-First-Project-2')
