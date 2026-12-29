# Custom YOLO Training Guide

## Overview
This directory contains tools for training a custom YOLO model to detect chairs in your specific environment.

---

## Quick Start

### Step 1: Extract Frames from Video
```bash
cd backend/training
python extract_frames.py --video ../../path/to/your/video.mp4 --output ../training_data/images --interval 30 --max_frames 150
```

This will extract ~150 frames from your video.

---

### Step 2: Annotate Images

#### Option A: Roboflow (Recommended - Easiest)

1. Go to [Roboflow](https://roboflow.com) and create free account
2. Create new project → Object Detection
3. Upload all images from `training_data/images/`
4. Annotate:
   - Draw bounding boxes around each chair
   - Label as "chair"
5. Generate dataset:
   - Split: 80% train, 20% validation
   - Format: YOLOv8
6. Download and extract to `training_data/`

#### Option B: LabelImg (Local Tool)

```bash
pip install labelImg
labelImg
```

1. Open directory: `training_data/images/`
2. Draw boxes around chairs (press 'w' to start)
3. Label as "chair"
4. Save (press 's')
5. Repeat for all images

---

### Step 3: Organize Dataset

Your `training_data/` folder should look like:
```
training_data/
├── images/
│   ├── train/
│   │   ├── frame_0001.jpg
│   │   ├── frame_0002.jpg
│   │   └── ...
│   └── val/
│       ├── frame_0100.jpg
│       └── ...
└── labels/
    ├── train/
    │   ├── frame_0001.txt
    │   ├── frame_0002.txt
    │   └── ...
    └── val/
        ├── frame_0100.txt
        └── ...
```

Each `.txt` file contains YOLO format annotations:
```
0 0.5 0.5 0.3 0.4
```
(class_id, center_x, center_y, width, height - all normalized 0-1)

---

### Step 4: Train Model

```bash
python train_model.py --data dataset.yaml --epochs 50 --img 640 --batch 16
```

**Training time**: 30 min - 2 hours depending on:
- Number of images
- GPU availability (10x faster than CPU)
- Number of epochs

**Monitor training**:
- Watch console output for loss/accuracy
- Check `runs/detect/custom_chair_detector/` for plots

---

### Step 5: Test Model

After training, test the model:

```bash
python test_model.py --model runs/detect/custom_chair_detector/weights/best.pt --video ../../path/to/test/video.mp4
```

---

### Step 6: Deploy Model

If results look good:

1. Copy trained model:
```bash
copy runs\detect\custom_chair_detector\weights\best.pt custom_chair_model.pt
```

2. Update `backend/core/engine.py`:
```python
# Change this line:
self.model = YOLO("yolov8x.pt")

# To this:
self.model = YOLO("training/custom_chair_model.pt")
```

3. Restart backend and test!

---

## Tips for Better Results

### Data Collection
- ✅ Extract frames from different parts of video
- ✅ Include various lighting conditions
- ✅ Include empty chairs and occupied chairs
- ✅ Aim for 100-200 images minimum

### Annotation
- ✅ Draw tight boxes around chairs
- ✅ Include partially visible chairs
- ✅ Be consistent with what counts as a "chair"
- ✅ Double-check all annotations

### Training
- ✅ Start with 50 epochs
- ✅ If accuracy low, train for 100 epochs
- ✅ Use GPU if available (much faster)
- ✅ Monitor validation loss - should decrease

---

## Troubleshooting

**Out of memory error**:
- Reduce batch size: `--batch 8` or `--batch 4`
- Reduce image size: `--img 416`

**Low accuracy**:
- Add more training images
- Train for more epochs (100-200)
- Check annotation quality

**Model not detecting chairs**:
- Verify annotations are correct
- Check if chairs look different in test video
- May need more diverse training data

---

## Files in This Directory

- `extract_frames.py` - Extract frames from video
- `train_model.py` - Train custom YOLO model
- `test_model.py` - Test trained model
- `dataset.yaml` - Dataset configuration
- `README.md` - This file
