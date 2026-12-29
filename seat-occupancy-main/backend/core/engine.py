import cv2
import threading
import time
import os
import numpy as np
import csv
from datetime import datetime

# Importing logic and DB structures
from backend.core.logic import SeatOccupancyLogic, Seat, Person, OccupancyStatus
from backend.db.database import SessionLocal
from backend.db.models import OccupancyLog

class VideoProcessor:
    def __init__(self, source=None):
        # 1. SETUP & CONFIGURATION
        self.source = source
        self.video_id = "live" 
        self.workspace_id = None # Current active workspace database ID
        self.processed_frames = 0
        self.total_frames = 0
        self.running = False
        self.processing_complete = False # Flag to indicate video finished
        self.logic = SeatOccupancyLogic()
        
        # Performance & Accuracy Tuning (DUAL-OPTIMIZED)
        self.SMOOTHING_ALPHA = 0.2    # 20% new data, 80% history
        self.CONF_PERSON = 0.15       # Lowered to 0.15 for better inclusivity (hijabs/clothing)
        self.CONF_CHAIR = 0.25        # Lowered to 0.25 to detect partially occluded chairs
        
        # State Management
        self.seats = []               # Confirmed seats
        self.candidate_seats = {}     # Temporary seats waiting to be confirmed
        self.recently_lost_seats = [] # History of seats that disappeared for ID reuse
        self.is_calibrated = False     # True after initial setup phase
        self._startup_frames = 100     # Number of frames for high-frequency chair detection
        self.seat_counter = 1          # Start IDs from 1
        
        # CSV Logging Setup
        self.log_dir = "backend/logs"
        self.csv_path = os.path.join(self.log_dir, "occupancy_data.csv")
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
        
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Seat_ID', 'Event', 'Status', 'Duration_Secs'])
        
        # Motion Detection Setup
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=True)
        self.motion_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        
        # Long-Term Memory (Permanent registry of assigned IDs and their visual ID)
        self.seat_registry = {} # {id: visual_fingerprint}

        # Recording Setup
        self.video_writer = None
        self.recording_path = os.path.join(self.log_dir, "processed_recording.mp4")
        self.source_fps = 25  # Will be updated when video is loaded

        # Threading & UI
        self.current_frame = None
        self.lock = threading.Lock()
        self._frame_count = 0
        self.is_custom_model = False  # Track if using custom or COCO model
        
        # Optimization States
        self.last_people = []
        self.last_chairs = []
        self.motion_detected = True
        
        # Diagnostic Attributes
        self.total_frames = 0
        self.current_idx = 0
        self.current_fps = 0
        
        self._load_models()

    def _load_models(self):
        """Loads the AI models. Uses Pose for joints and YOLO11 for better chair detection."""
        from ultralytics import YOLO
        print(" Loading AI Models...")
        try:
            # 1. Load Person/Pose Model (OpenVINO optimized if available)
            pose_ov = "backend/yolo11n-pose_openvino_model"
            if os.path.exists(pose_ov):
                try:
                    self.person_model = YOLO(pose_ov, task='pose')
                    print(" Using OpenVINO Optimized YOLO11 Pose (3x Faster!)")
                except Exception as e:
                    print(f" OpenVINO Pose load failed, falling back to standard: {e}")
                    self.person_model = YOLO("yolo11n-pose.pt")
            else:
                self.person_model = YOLO("yolo11n-pose.pt")
                print(" Using Standard YOLO11 Pose model")
            
            # 2. Load Chair Model (OpenVINO Medium for best accuracy + speed)
            chair_ov = "backend/yolo11m_openvino_model"
            if os.path.exists(chair_ov):
                try:
                    self.model = YOLO(chair_ov, task='detect')
                    self.is_custom_model = False
                    print(" Using OpenVINO Optimized YOLO11m (Medium Accuracy + High Speed!)")
                except Exception as e:
                    print(f" OpenVINO Chair model load failed, falling back to standard: {e}")
                    self.model = YOLO("yolo11m.pt")
                    self.is_custom_model = False
            else:
                try:
                    self.model = YOLO("yolo11m.pt")
                    self.is_custom_model = False
                    print(" Using Standard YOLO11m (Medium) COCO pretrained")
                except:
                    self.model = YOLO("yolo11n.pt")
                    print(" Falling back to YOLO11n (Nano)")

            try:
                # 3. Load Gender Network
                self.gender_net = cv2.dnn.readNetFromCaffe("backend/gender_deploy.prototxt", "backend/gender_net.caffemodel")
                print(" Loaded Gender Network")
            except Exception as e:
                print(f" Failed to load Gender Network: {e}")
                self.gender_net = None

            # Warm up
            self.person_model.predict(np.zeros((640, 640, 3), dtype=np.uint8), device='cpu', verbose=False)
            self.model.predict(np.zeros((640, 640, 3), dtype=np.uint8), device='cpu', verbose=False)
            print(" AI Models Initialized.")
        except Exception as e:
            print(f" Critical error in _load_models: {e}")
            import traceback
            traceback.print_exc()

    # --- GEOMETRY HELPERS ---
    def _calculate_iou(self, poly1, poly2):
        """Math: Checks how much two rectangles overlap (Intersection over Union)."""
        # poly is [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        x1, y1 = poly1[0]
        x2, y2 = poly1[2]
        x3, y3 = poly2[0]
        x4, y4 = poly2[2]
        
        inter_x1, inter_y1 = max(x1, x3), max(y1, y3)
        inter_x2, inter_y2 = min(x2, x4), min(y2, y4)
        
        inter_area = max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)
        area1 = (x2 - x1) * (y2 - y1)
        area2 = (x4 - x3) * (y4 - y3)
        
        return inter_area / float(area1 + area2 - inter_area + 1e-6)

    def _calculate_containment(self, poly1, poly2):
        """Checks how much of poly2 is contained within poly1."""
        x1, y1 = poly1[0]
        x2, y2 = poly1[2]
        x3, y3 = poly2[0]
        x4, y4 = poly2[2]
        
        inter_x1, inter_y1 = max(x1, x3), max(y1, y3)
        inter_x2, inter_y2 = min(x2, x4), min(y2, y4)
        
        inter_area = max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)
        area2 = (x4 - x3) * (y4 - y3)
        
        return inter_area / float(area2 + 1e-6)

    def _apply_nms(self, items, iou_threshold=0.5):
        """Standard Non-Maximum Suppression to filter overlapping detections."""
        if not items: return []
        
        # Sort by confidence descending
        sorted_items = sorted(items, key=lambda x: x.confidence, reverse=True)
        keep = []
        
        while sorted_items:
            best = sorted_items.pop(0)
            keep.append(best)
            
            # Filter remaining items that overlap significantly with 'best'
            sorted_items = [
                item for item in sorted_items 
                if self._calculate_iou(best.polygon if hasattr(best, 'polygon') else best, 
                                     item.polygon if hasattr(item, 'polygon') else item) < iou_threshold
            ]
        return keep

    def smooth_polygon(self, old_poly, new_poly):
        """Smoothing: Blends the old box position with the new one for stability."""
        old_np = np.array(old_poly)
        new_np = np.array(new_poly)
        smoothed = (old_np * (1 - self.SMOOTHING_ALPHA)) + (new_np * self.SMOOTHING_ALPHA)
        return [tuple(map(int, p)) for p in smoothed]

    def _suppress_contained_boxes(self, items):
        """
        Removes boxes that are significantly smaller and contained within larger boxes.
        This targets 'armrest' detections that are inside the main 'chair' box.
        """
        if not items: return []
        
        # Sort by area descending (largest first)
        def get_area(item):
            poly = item.polygon if hasattr(item, 'polygon') else item
            x1, y1 = poly[0]
            x2, y2 = poly[2]
            return (x2 - x1) * (y2 - y1)

        sorted_items = sorted(items, key=get_area, reverse=True)
        keep = []
        
        while sorted_items:
            # Take the largest remaining item
            large = sorted_items.pop(0)
            large_area = get_area(large)
            keep.append(large)
            
            # Check remaining smaller items
            remaining = []
            for small in sorted_items:
                small_area = get_area(small)
                
                # If small is tiny compared to large (e.g. < 50%)
                if small_area < 0.5 * large_area:
                    # Check overlap. If mostly inside large, discard it.
                    # We use IoU check but relative to SMALL area (Coverage)
                    intersection = self._calculate_iou_area(large.polygon, small.polygon)
                    coverage = intersection / small_area if small_area > 0 else 0
                    
                    if coverage > 0.6: # If 60% of small box is inside large box
                        continue # Discard small box (it's likely a part)
                
                remaining.append(small)
            sorted_items = remaining
            
        return keep

    def _calculate_iou_area(self, poly1, poly2):
        """Helper to get just the intersection area"""
        x1, y1 = poly1[0]
        x2, y2 = poly1[2]
        x3, y3 = poly2[0]
        x4, y4 = poly2[2]
        
        inter_x1, inter_y1 = max(x1, x3), max(y1, y3)
        inter_x2, inter_y2 = min(x2, x4), min(y2, y4)
        
        return max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)

    def _extract_visual_fingerprint(self, frame, polygon):
        """Computes a visual signature (HSV Histogram) for a seat area."""
        try:
            poly_np = np.array(polygon, dtype=np.int32)
            x, y, w, h = cv2.boundingRect(poly_np)
            
            # Extract RoI
            roi = frame[y:y+h, x:x+w]
            if roi.size == 0: return None
            
            # Convert to HSV and compute Histogram
            hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv_roi], [0, 1], None, [16, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
            return hist
        except:
            return None

    def _merge_overlapping_seats(self):
        """Merges seats that have drifted into each other."""
        if len(self.seats) < 2: return
        
        merged = []
        skip_indices = set()
        
        # Sort by size (keep larger ones usually)
        sorted_seats = sorted(self.seats, key=lambda s: (s.polygon[2][0]-s.polygon[0][0]) * (s.polygon[2][1]-s.polygon[0][1]), reverse=True)
        
        for i, s1 in enumerate(sorted_seats):
            if i in skip_indices: continue
            
            # Check against all others
            for j in range(i + 1, len(sorted_seats)):
                if j in skip_indices: continue
                s2 = sorted_seats[j]
                
                iou = self._calculate_iou(s1.polygon, s2.polygon)
                contain1 = self._calculate_containment(s1.polygon, s2.polygon)
                contain2 = self._calculate_containment(s2.polygon, s1.polygon)
                
                # Merge if IOU is high (>0.3) OR one is mostly inside another (>0.7)
                if iou > 0.3 or contain1 > 0.7 or contain2 > 0.7:
                    # Keep s1 (larger), mark s2 for removal
                    skip_indices.add(j)
                    print(f" Merging duplicate seat {s2.id} into {s1.id} (IOU: {iou:.2f}, Contain: {max(contain1, contain2):.2f})")
            
            merged.append(s1)
        
        self.seats = merged

    def set_source(self, source, video_id="live", workspace_id=None):
        """Update the video source (file path or camera index)"""
        print(f"Switching source to: {source} (VideoID: {video_id}, WorkspaceID: {workspace_id})")
        self.stop()
        with self.lock:
            self.reset_state()  
            self.source = source
            self.video_id = video_id
            self.workspace_id = workspace_id
            self.processed_frames = 0
            self.total_frames = 0
            self.seat_registry = {} 
        time.sleep(1) 
        self.start()

    def reset_state(self):
        """Resets all tracking and occupancy state."""
        print(" RESETTING ENGINE STATE...")
        self.seats = []
        self.candidate_seats = {}
        self.recently_lost_seats = []
        self.last_people = []
        self.last_chairs = []
        self._frame_count = 0
        self.previous_status_map = {}
        self.is_calibrated = False
        self.motion_detected = True
        self.processing_complete = False
        self.seat_counter = 1 # Reset ID counter to 1
        self.gender_history = {} # Reset Gender mapping

        
        # Close any previous video writer
        if self.video_writer is not None:
            self.video_writer.release()
            self.video_writer = None
        
        if hasattr(self, 'person_model') and hasattr(self.person_model, 'predictor'):
            self.person_model.predictor = None # Force tracker reset
            
        # Clear/Overwrite the CSV log for the new session
        try:
            with open(self.csv_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Seat_ID', 'Event', 'Status', 'Duration_Secs'])
            print(f" CSV Log reset for new session: {self.csv_path}")
        except Exception as e:
            print(f" Failed to reset CSV log: {e}")

    def start(self):
        if self.running: return
        self.running = True
        threading.Thread(target=self.process_loop, daemon=True).start()

    def stop(self):
        self.running = False

    def run_yolo_inference(self, frame, detect_chairs=True):
        """The 'Eyes' of the code: Detects bodies and furniture."""
        # 1. OPTIMIZATION: Motion Check
        # If motion is extremely low, skip inference and return last results
        motion_ratio = getattr(self, 'current_motion_ratio', 1.0)
        if motion_ratio < 0.005 and self._frame_count > self._startup_frames:
            if self._frame_count % 100 == 0:
                print(" SpeedMode: Skipping inference due to low motion")
            return self.last_people, self.last_chairs

        people = list(self.last_people)
        chairs = list(self.last_chairs)
        self._frame_count += 1
        
        try:
            # 2. People Detection: Every 2 frames (30 FPS -> 15 Pose FPS)
            if self._frame_count % 2 == 0:
                p_results = self.person_model.track(
                    frame, persist=True, tracker="botsort.yaml", 
                    verbose=False, conf=self.CONF_PERSON, classes=[0], device='cpu'
                )

                if p_results and len(p_results) > 0 and p_results[0].boxes:
                    res = p_results[0]
                    new_people = []
                    for i, box in enumerate(res.boxes):
                        track_id = int(box.id.item()) if box.id is not None else i
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        conf = float(box.conf[0])
                        
                        kpts = []
                        if res.keypoints is not None and len(res.keypoints.data) > i:
                            kpts = res.keypoints.data[i].tolist()
                        
                        person = Person(id=track_id, bbox=(x1, y1, x2, y2), keypoints=kpts, confidence=conf)
                        
                        if getattr(self, 'gender_net', None) is not None:
                            try:
                                # Crop upper 1/3 of the person assuming face is there
                                head_h = max(20, (y2 - y1) // 3)
                                cy1, cy2 = max(0, y1), min(frame.shape[0], y1 + head_h)
                                cx1, cx2 = max(0, x1), min(frame.shape[1], x2)
                                person_crop = frame[cy1:cy2, cx1:cx2]
                                
                                if person_crop.shape[0] > 10 and person_crop.shape[1] > 10:
                                    blob = cv2.dnn.blobFromImage(person_crop, 1.0, (227, 227), (78.4263377603, 87.7689143744, 114.895847746), swapRB=False)
                                    self.gender_net.setInput(blob)
                                    gender_preds = self.gender_net.forward()
                                    # Swapped logic: index 1 is Male, index 0 is Female
                                    gender_val = "Male" if gender_preds[0][1] > gender_preds[0][0] else "Female"
                                    
                                    # Smoothing
                                    if getattr(self, 'gender_history', None) is None: self.gender_history = {}
                                    hist = self.gender_history.get(track_id, [])
                                    hist.append(gender_val)
                                    # Increase smoothing duration to 90 frames (~3 sec) to effectively stop flickering
                                    if len(hist) > 90: hist.pop(0)
                                    self.gender_history[track_id] = hist
                                    
                                    person.gender = max(set(hist), key=hist.count)
                            except Exception as e:
                                pass
                        
                        new_people.append(person)
                    people = new_people
                    self.last_people = people

            # 3. Chair Detection: 
            # - Every frame during 'startup' for fast calibration (100 frames)
            # - Every 60 frames normally (saves massive CPU as chairs don't move)
            high_freq = self._frame_count < self._startup_frames
            check_interval = 30 # Sync every 1 second (was 60)
            
            if detect_chairs or high_freq or self._frame_count % check_interval == 0:
                if self._frame_count % check_interval == 0:
                    print(f" SpeedMode: Syncing chair positions (Frame {self._frame_count})")
                # Use appropriate class filtering based on model type
                if self.is_custom_model:
                    # Custom model: class 0 = chair (trained on custom dataset)
                    c_results = self.model.predict(
                        frame, 
                        verbose=False, 
                        conf=self.CONF_CHAIR, 
                        device='cpu', 
                        imgsz=320,      # Small imgsz for speed
                        augment=False,  # NO TTA (Massive speedup)
                        classes=[0]  
                    )
                else:
                    # COCO pretrained: chair, couch ONLY
                    c_results = self.model.predict(
                        frame, 
                        verbose=False, 
                        conf=self.CONF_CHAIR, 
                        device='cpu', 
                        imgsz=320,      # Small imgsz for speed
                        augment=False,  # NO TTA (Massive speedup)
                        classes=[56, 57]  
                    )
                
                if c_results and len(c_results) > 0 and c_results[0].boxes:
                    new_chairs = []
                    frame_area = frame.shape[0] * frame.shape[1]
                    for i, box in enumerate(c_results[0].boxes):
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        w, h = x2 - x1, y2 - y1
                        
                        # GEOMETRIC DESK FILTER
                        # 1. Aspect Ratio: Chairs are vertical/square. Tables/Desks are wide.
                        #    Reject if width is more than 3x height (allow wide partials)
                        #    Reject if height is more than 5x width (allow narrow partials)
                        r = w / h
                        if r > 3.0 or r < 0.2:
                            continue
                            
                        #    - Max: A single chair shouldn't take more than 10% of a 640x360 room view
                        #    - Min: A chair must be at least 0.2% of the frame (allows small partials)
                        area_ratio = (w * h) / frame_area
                        if area_ratio > 0.10 or area_ratio < 0.002:
                            continue

                        conf = float(box.conf[0])
                        poly = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
                        new_chairs.append(Seat(id=f"seat_{i}", polygon=poly, confidence=conf))
                    
                    # 3. Suppress contained boxes (Armrests inside Chairs)
                    new_chairs = self._suppress_contained_boxes(new_chairs)

                    # Apply NMS on chair detections
                    chairs = self._apply_nms(new_chairs, iou_threshold=0.2)
                    self.last_chairs = chairs

                    self.last_chairs = chairs

        except Exception as e:
            print(f" YOLO Inference Error: {e}")
            import traceback
            traceback.print_exc()

        # Debug logging every 30 frames (heartbeat)
        if self._frame_count % 30 == 0:
            if hasattr(self, '_last_time'):
                now = time.time()
                self.current_fps = 30 / (now - self._last_time)
                self._last_time = now
            else:
                self._last_time = time.time()
                
            pct = (self.current_idx / self.total_frames * 100) if self.total_frames > 0 else 0
            print(f" Heartbeat: Frame {self._frame_count} (Pos: {self.current_idx}/{self.total_frames}, {pct:.1f}%) | FPS: {self.current_fps:.1f} | Detected {len(people)}p, {len(chairs)}c | Motion: {motion_ratio:.4f}")

        return people, chairs

    def process_loop(self):
        """The 'Brain': Runs the logic loop continuously."""
        self.processed_frames = 0

        while self.running:
            if self.source is None:
                time.sleep(1)
                continue
            
            cap = cv2.VideoCapture(self.source)
            if not cap.isOpened():
                print(f"FAILED to open source: {self.source}")
                self.source = None
                continue

            db = SessionLocal()
            self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.processed_frames = 0 # Explicitly reset
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps == 0: fps = 25
            self.source_fps = fps
            print(f"Successfully opened source. Total Frames: {self.total_frames}, FPS: {fps}")

            # Setup Video Writer for recording (only for file sources)
            if isinstance(self.source, str) and os.path.exists(self.source):
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                self.video_writer = cv2.VideoWriter(self.recording_path, fourcc, fps, (640, 360))
                print(f" Recording to: {self.recording_path}")

            while self.running and self.source is not None:
                try:
                    self.current_idx = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                    ret, frame = cap.read()
                    if not ret: 
                        if isinstance(self.source, str) and os.path.exists(self.source):
                            print(f" Video processing complete.")
                            # Close video writer
                            if self.video_writer is not None:
                                self.video_writer.release()
                                self.video_writer = None
                                print(f" Recording saved to: {self.recording_path}")
                            # Use video time for final summary
                            video_time = self.current_idx / fps if fps > 0 else 0
                            self._log_final_summary(video_time)
                            self.processed_frames = self.total_frames # Done
                            self.processing_complete = True
                            self.source = None # Stop processing this source
                            continue # Will hit outer loop and sleep
                        else:
                            print(f" Source ended (Camera/Stream).")
                            break
                    
                    if frame is None or frame.size == 0: continue
                    
                    # Target 640x360 for CPU efficiency (Massive speedup vs 720p)
                    frame = cv2.resize(frame, (640, 360))
                    
                    # Compute Motion Mask
                    fg_mask = self.bg_subtractor.apply(frame)
                    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, self.motion_kernel)
                    
                    # Optimization: Global Motion Ratio
                    motion_pixels = cv2.countNonZero(fg_mask)
                    self.current_motion_ratio = motion_pixels / (frame.shape[0] * frame.shape[1])
                    
                    detected_people, detected_chairs = self.run_yolo_inference(frame)
                    
                    # Use VIDEO TIME instead of wall clock for accurate duration tracking
                    if isinstance(self.source, str):
                        current_time = self.current_idx / fps if fps > 0 else 0
                    else:
                        current_time = time.time()  # Live camera uses wall clock

                    # --- GHOST SEAT (INFERENCE) LOGIC ---
                    # If startup phase (first few seconds), infer seats under sitting people if no chair detected
                    if self._frame_count < self._startup_frames:
                        for p in detected_people:
                            # 1. Check if person is "sitting" based on pose/shape logic
                            if self.logic.is_sitting_inferred(p):
                                # 2. Check if they overlap ANY existing seat (or candidate)
                                px1, py1, px2, py2 = p.bbox
                                p_poly = [(px1, py1), (px2, py1), (px2, py2), (px1, py2)]
                                
                                overlaps_seat = False
                                for seat in self.seats:
                                    if self._calculate_iou(seat.polygon, p_poly) > 0.05:
                                        overlaps_seat = True; break
                                
                                # 2b. Check overlap with NEWLY detected chairs (real YOLO detections)
                                if not overlaps_seat:
                                    for chair in detected_chairs:
                                        if self._calculate_iou(chair.polygon, p_poly) > 0.05:
                                            overlaps_seat = True; break

                                # 3. If NO overlap, create GHOST SEAT
                                if not overlaps_seat:
                                    # Heuristc: Seat is roughly the bottom 40% of the person's bounding box
                                    ph = py2 - py1
                                    sy1 = int(py1 + 0.5 * ph) # Start at middle of person
                                    ghost_poly = [(px1, sy1), (px2, sy1), (px2, py2), (px1, py2)]
                                    
                                    # Create fake chair object and inject it into the pipeline
                                    # We use a lower ID offset to avoid conflicts, or just let counter handle it
                                    ghost_chair = Seat(id=f"ghost_{p.id}", polygon=ghost_poly, confidence=0.6)
                                    detected_chairs.append(ghost_chair)
                                    if self._frame_count % 30 == 0:
                                        print(f" Ghost Seat inferred under Person {p.id}")

                    # 1. Update Seat Positions & ID Stability
                    with self.lock:
                        for new_chair in detected_chairs:
                            match_found = False
                            for seat in self.seats:
                                # Adaptive Relocation: Lower overlap required to follow moved seats (0.2)
                                if self._calculate_iou(seat.polygon, new_chair.polygon) > 0.2:
                                    # Weighted smoothing keeps seats from jumping around
                                    seat.polygon = self.smooth_polygon(seat.polygon, new_chair.polygon)
                                    seat.last_seen = current_time
                                    match_found = True
                                    
                                    if not getattr(seat, 'is_static', False):
                                        seat.detection_count = getattr(seat, 'detection_count', 0) + 1
                                        if seat.detection_count > 5: # GRADUATED FASTER (was 50)
                                            seat.is_static = True
                                            print(f" Seat {seat.id} locked as static.")
                                    break
                            
                            if not match_found:
                                # Try to reuse ID from recently lost seats
                                reuse_id = None
                                for lost_entry in self.recently_lost_seats:
                                    if self._calculate_iou(lost_entry['seat'].polygon, new_chair.polygon) > 0.7:
                                        reuse_id = lost_entry['seat'].id
                                        self.recently_lost_seats.remove(lost_entry)
                                        break
                                
                                # Manage candidates for graduation
                                self._manage_candidates(new_chair, current_time, reuse_id)

                        # Cleanup stale seats
                        for s in self.seats[:]:
                            # PERMANENT LOCKING: Static seats get 2 hours patience (effectively locked)
                            patience = 7200.0 if getattr(s, 'is_static', False) else 15.0
                            if current_time - getattr(s, 'last_seen', 0) >= patience:
                                self.recently_lost_seats.append({'seat': s, 'lost_at': current_time})
                                self.seats.remove(s)
                        
                        # Cleanup lost seats history (keep 60s)
                        self.recently_lost_seats = [l for l in self.recently_lost_seats if current_time - l['lost_at'] < 60.0]
                        self.candidate_seats = {cid: c for cid, c in self.candidate_seats.items() if current_time - c['last_seen'] < 3.0}

                        # 1b. Periodic Merge: If seats have drifted and overlap too much, merge them
                        # 1b. Periodic Merge: Every 10 frames (was 30)
                        if self._frame_count % 10 == 0:
                             self._merge_overlapping_seats()

                    # 2. Update Occupancy & Logging
                    for seat in self.seats: # Reading is fine here as we are in same thread, but status update is okay
                        # Calculate Motion Score for this seat
                        pts = np.array(seat.polygon, dtype=np.int32)
                        mask = np.zeros(fg_mask.shape, dtype=np.uint8)
                        cv2.fillPoly(mask, [pts], 255)
                        
                        motion_pixels = cv2.countNonZero(cv2.bitwise_and(fg_mask, mask))
                        seat_area = cv2.contourArea(pts)
                        motion_score = (motion_pixels / seat_area) if seat_area > 0 else 0
                        
                        old_status = seat.status
                        self.logic.update_seat_state(seat, detected_people, current_time, motion_score)
                        
                        # Debug: Log occupancy changes
                        if old_status != seat.status:
                            print(f" Seat {seat.id}: {old_status.value} → {seat.status.value}")
                            if seat.status.value == "OCCUPIED":
                                print(f"    Person {seat.occupant_id} confirmed seated")
                        
                        if old_status != seat.status:
                            self._log_status_change(db, seat, old_status, current_time)
                    
                    if self._frame_count % 30 == 0:
                        if len(self.seats) > 0:
                            occupied = len([s for s in self.seats if s.status.value == "OCCUPIED"])
                            verifying = len([s for s in self.seats if s.status.value == "VERIFYING"])
                            print(f" Occupancy: {occupied} occupied, {verifying} verifying, {len(self.seats)-occupied-verifying} available")
                    # 3. Visualization
                    self.draw_overlays(frame, detected_people)
                    
                    # Write annotated frame to recording
                    if self.video_writer is not None:
                        self.video_writer.write(frame)
                    
                    with self.lock:
                        self.current_frame = frame.copy()

                except Exception as e:
                    print(f"Error in loop: {e}")
                    import traceback
                    traceback.print_exc()
                    break
            
            db.close()
            cap.release()

    def _manage_candidates(self, new_chair, current_time, reuse_id=None):
        """Wait for 3 frames of consistent detection before confirming a seat."""
        # DUPLICATE GUARD: Check if this candidate overlaps ANY existing seat (aggressive check)
        for seat in self.seats:
             # STRICTER: If it overlaps even slightly (10%), reject it. Prevents double-counting.
             iou = self._calculate_iou(seat.polygon, new_chair.polygon)
             cont = self._calculate_containment(seat.polygon, new_chair.polygon)
             if iou > 0.10 or cont > 0.5:
                 return # It's likely a duplicate or shadow, ignore

        best_cand_id = None
        max_iou = 0
        for cid, cand in self.candidate_seats.items():
            iou = self._calculate_iou(cand['seat'].polygon, new_chair.polygon)
            if iou > max_iou:
                max_iou = iou
                best_cand_id = cid
        
        if best_cand_id and max_iou > 0.5:
            self.candidate_seats[best_cand_id]['count'] += 1
            self.candidate_seats[best_cand_id]['last_seen'] = current_time
            self.candidate_seats[best_cand_id]['seat'].polygon = new_chair.polygon
            
            # Startup Acceleration: Confirm chairs faster at start (was 120 frames)
            grad_threshold = 30 if self._frame_count < self._startup_frames else 120
            if self.candidate_seats[best_cand_id]['count'] >= grad_threshold:
                grad_seat = self.candidate_seats[best_cand_id]['seat']
                grad_hist = self._extract_visual_fingerprint(self.current_frame, grad_seat.polygon)
                grad_seat.visual_fingerprint = grad_hist

                # Assign sequential ID if not reusing one
                if reuse_id:
                    grad_seat.id = reuse_id
                else:
                    # LONG-TERM Re-ID: Try to match visual fingerprint against registry
                    best_visual_id = None
                    best_sim = 0
                    
                    # Filter for IDs not currently on screen
                    active_ids = {s.id for s in self.seats}
                    for reg_id, reg_hist in self.seat_registry.items():
                        if reg_id in active_ids: continue
                        if reg_hist is not None and grad_hist is not None:
                            # Use Correlation comparison (higher is better)
                            sim = cv2.compareHist(reg_hist, grad_hist, cv2.HISTCMP_CORREL)
                            if sim > best_sim:
                                best_sim = sim
                                best_visual_id = reg_id
                    
                    if best_visual_id and best_sim > 0.8:
                        print(f" Re-ID SUCCESS: Found visual match for {best_visual_id} (sim={best_sim:.2f})")
                        grad_seat.id = best_visual_id
                    else:
                        grad_seat.id = f"Seat_{self.seat_counter}"
                        self.seat_counter += 1
                
                # Update/Store in registry
                self.seat_registry[grad_seat.id] = grad_hist
                
                grad_seat.last_seen = current_time
                self.seats.append(grad_seat)
                del self.candidate_seats[best_cand_id]
                print(f" New Seat Registered: {grad_seat.id}")

                # LOG: Detection event
                self._write_csv_event(current_time, grad_seat.id, "DETECTION", grad_seat.status.value, 0)
        else:
            cid = f"cand_{int(current_time*1000)%10000}"
            self.candidate_seats[cid] = {'seat': new_chair, 'count': 1, 'last_seen': current_time}

    def _log_status_change(self, db, seat, old_status, current_time):
        """Handles Database and CSV logging for status transitions."""
        try:
            # 1. CSV Event Logging
            duration = 0
            # If we just became AVAILABLE, record how long we WERE occupied
            if seat.status == OccupancyStatus.AVAILABLE and (old_status == OccupancyStatus.OCCUPIED or old_status == OccupancyStatus.OCCLUDED):
                duration = int(seat.session_duration)
            
            self._write_csv_event(current_time, seat.id, "STATUS_CHANGE", seat.status.value, duration)

            # 2. Database Logging (Sessions only)
            if seat.status == OccupancyStatus.OCCUPIED and old_status == OccupancyStatus.VERIFYING:
                log = OccupancyLog(
                    seat_id=seat.id,
                    video_id=self.video_id,
                    workspace_id=self.workspace_id, # Log the workspace
                    person_id=seat.occupant_id,
                    start_time=datetime.fromtimestamp(seat.occupancy_start_time)
                )
                db.add(log)
                db.commit()
            elif seat.status == OccupancyStatus.AVAILABLE and (old_status == OccupancyStatus.OCCUPIED or old_status == OccupancyStatus.OCCLUDED):
                last_log = db.query(OccupancyLog).filter_by(seat_id=seat.id, end_time=None).order_by(OccupancyLog.id.desc()).first()
                if last_log:
                    last_log.end_time = datetime.fromtimestamp(current_time)
                    last_log.duration_seconds = seat.session_duration
                    db.commit()
        except Exception as e:
            print(f"Logging error: {e}")
            db.rollback()

    def _write_csv_event(self, current_time, seat_id, event, status, duration):
        """Helper to write a single event row to CSV."""
        try:
            timestamp_str = datetime.fromtimestamp(current_time).strftime('%Y-%m-%d %H:%M:%S')
            with open(self.csv_path, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([timestamp_str, seat_id, event, status, duration])
        except Exception as e:
            print(f"CSV Write error: {e}")

    def _log_final_summary(self, current_time):
        """Writes the final state of all seats when the video ends."""
        print(" Logging final summary for all seats...")
        for seat in self.seats:
            duration = int(seat.session_duration) if seat.status in [OccupancyStatus.OCCUPIED, OccupancyStatus.OCCLUDED] else 0
            self._write_csv_event(current_time, seat.id, "VIDEO_END", seat.status.value, duration)

    def _log_all_seats_periodic(self, current_time):
        # Deprecated: Using event-based logging now
        pass

    def draw_overlays(self, frame, people):
        # 0. Draw Engine Diagnostics
        timestamp = time.strftime("%H:%M:%S")
        cv2.putText(frame, f"LIVE: {timestamp} | Frame: {self._frame_count}", (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        motion_ratio = getattr(self, 'current_motion_ratio', 0.0)
        if motion_ratio < 0.005 and self._frame_count > self._startup_frames:
            cv2.putText(frame, " SpeedMode: Static Scene (Skipping AI)", (10, 60), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # Draw Seats
        for seat in self.seats:
            color = (0, 255, 0) # Green
            if seat.status == OccupancyStatus.OCCUPIED: color = (0, 0, 255) # Red
            elif seat.status == OccupancyStatus.OCCLUDED: color = (0, 255, 255) # Yellow
            elif seat.status == OccupancyStatus.VERIFYING: color = (0, 165, 255) # Orange
            
            pts = list(seat.polygon)
            cv2.rectangle(frame, pts[0], pts[2], color, 2)
            
            # Seat ID & Status Label
            duration_secs = int(seat.session_duration if seat.status in [OccupancyStatus.OCCUPIED, OccupancyStatus.OCCLUDED] else seat.overlap_duration)
            motion_tag = f" M:{getattr(seat, 'last_motion_score', 0):.2f}"
            if seat.status == OccupancyStatus.OCCUPIED:
                status_text = f"{seat.id}: OCCUPIED {duration_secs//60:02d}:{duration_secs%60:02d}{motion_tag}"
            elif seat.status == OccupancyStatus.OCCLUDED:
                oc_time = int(time.time() - seat.occlusion_start_time)
                status_text = f"{seat.id}: OCCLUDED ({oc_time}s){motion_tag}"
            elif seat.status == OccupancyStatus.VERIFYING:
                status_text = f"{seat.id}: VERIFYING {duration_secs}s{motion_tag}"
            else:
                status_text = f"{seat.id}: AVAILABLE{motion_tag}"
            cv2.putText(frame, status_text, (pts[0][0], pts[0][1]-10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # Draw People
        for p in people:
            x1, y1, x2, y2 = p.bbox
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 1)
            label = f"ID:{p.id}"
            if p.gender:
                label += f" ({p.gender})"
            cv2.putText(frame, label, (x1, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)
            
            # Draw Skeleton if keypoints exist
            if p.keypoints and len(p.keypoints) > 0:
                skeleton_pairs = [(5, 6), (5, 11), (6, 12), (11, 12), (11, 13), (12, 14), (13, 15), (14, 16)]
                for pair in skeleton_pairs:
                    if len(p.keypoints) > max(pair):
                        pt1, pt2 = p.keypoints[pair[0]], p.keypoints[pair[1]]
                        if len(pt1) >= 3 and len(pt2) >= 3 and pt1[2] > 0.3 and pt2[2] > 0.3:
                            cv2.line(frame, (int(pt1[0]), int(pt1[1])), (int(pt2[0]), int(pt2[1])), (0, 255, 0), 2)

    def generate_frames(self):
        """Generator function for MJPEG streaming"""
        blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(blank_frame, "Status: IDLE / Waiting for Source", (50, 240), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        ret, buffer = cv2.imencode('.jpg', blank_frame)
        blank_bytes = buffer.tobytes() if ret else b''

        try:
            while True:
                frame_bytes = None
                with self.lock:
                    if self.current_frame is not None:
                         try:
                            ret, buffer = cv2.imencode('.jpg', self.current_frame)
                            if ret: frame_bytes = buffer.tobytes()
                         except: pass
                
                if frame_bytes:
                    yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                    time.sleep(0.04) 
                else:
                    yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + blank_bytes + b'\r\n')
                    time.sleep(0.5) 
        except GeneratorExit: pass
        except Exception as e: print(f"Stream generator error: {e}")
