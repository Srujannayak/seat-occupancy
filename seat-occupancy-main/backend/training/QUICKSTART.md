# Quick Start Guide - Roboflow Dataset Training

## You've Already Done the Hard Part! 🎉

Your dataset is annotated in Roboflow. Now just 3 simple steps to train and deploy:

---

## Step 1: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This installs `roboflow` and other needed packages.

---

## Step 2: Download Dataset & Train

```bash
cd training

# Download your annotated dataset from Roboflow
python download_dataset.py

# Train the model (will take 30 min - 2 hours)
python train_roboflow.py
```

**What happens during training:**
- Downloads your Roboflow dataset
- Trains YOLOv8 for 100 epochs
- Saves best model automatically
- Creates training plots to review

**Monitor progress:**
- Watch console for loss/accuracy metrics
- Lower loss = better model
- Training auto-stops if no improvement

---

## Step 3: Deploy Trained Model

After training completes:

### Test the model first:
```bash
python test_model.py --model custom_chair_model.pt --video path/to/test/video.mp4
```

### If results look good, deploy:

**Edit** `backend/core/engine.py` line ~29:

```python
# Change from:
self.model = YOLO("yolov8x.pt")

# To:
self.model = YOLO("training/custom_chair_model.pt")
```

### Restart backend:
```bash
cd ..
python -m backend.main
```

---

## That's It!

Your custom-trained model will now detect chairs in your specific environment.

---

## Troubleshooting

**Out of memory during training:**
- Edit `train_roboflow.py`
- Change `batch_size = 16` to `batch_size = 8` or `4`

**Training taking too long:**
- It's normal (30 min - 2 hours)
- You can stop early (Ctrl+C) and use last checkpoint
- Model improves with more epochs

**Model not detecting well:**
- Train for more epochs (change `epochs = 100` to `200`)
- Add more training images to Roboflow
- Check if test video looks similar to training images
