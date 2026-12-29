import time
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional

class OccupancyStatus(Enum):
    AVAILABLE = "AVAILABLE"
    VERIFYING = "VERIFYING"
    OCCUPIED = "OCCUPIED"
    OCCLUDED = "OCCLUDED"

@dataclass
class Person:
    id: int
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    keypoints: List[Tuple[float, float]]  # Pose keypoints (x, y)
    confidence: float
    gender: Optional[str] = None


@dataclass
class Seat:
    id: str
    polygon: List[Tuple[int, int]]  # Defined area of the seat
    status: OccupancyStatus = OccupancyStatus.AVAILABLE
    occupant_id: int = None
    last_occupied_time: float = 0
    overlap_duration: float = 0
    occlusion_start_time: float = 0 
    verification_start_time: float = 0
    last_seen: float = 0
    confidence: float = 0
    occupancy_start_time: float = 0
    session_duration: float = 0 # Persistent duration for the current occupant
    is_static: bool = False     # True if seat is consistently detected
    detection_count: int = 0    # For locking logic
    last_motion_score: float = 0 # New: Track historical motion
    visual_fingerprint: any = None # New: For Re-ID (Type: np.ndarray)

class SeatOccupancyLogic:
    def __init__(self):
        # Configuration Thresholds (AGGRESSIVE FOR BETTER DETECTION)
        self.MIN_OVERLAP_DURATION = 6.0    # 6 seconds for maximum stability (was 4.0s)
        self.OCCLUSION_PATIENCE = 15.0     # Longer patience during occlusion
        self.VERIFICATION_PATIENCE = 1.0   # Shorter verification window
        self.POSITIONAL_IOU_THRESHOLD = 0.1  # Very low threshold for easier detection 
        self.MIN_POSTURE_CONF = 0.6          # Require decent posture confidence
        self._frame_count = 0                # To throttle debug logging

    def _calculate_angle(self, a, b, c):
        """Calculate angle between three points (a, b, c) at vertex b."""
        import math
        try:
            # Vector 1: b -> a
            # Vector 2: b -> c
            ang = math.degrees(
                math.atan2(c[1]-b[1], c[0]-b[0]) - math.atan2(a[1]-b[1], a[0]-b[0])
            )
            ang = abs(ang)
            if ang > 180: ang = 360 - ang
            return ang
        except:
            return 180 # Assume straight if error
    
    def _calculate_distance(self, p1, p2):
        import math
        return math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)

    def is_sitting_inferred(self, person: Person) -> bool:
        """
        Pure Pose Check: heuristic to guess if a person is sitting 
        WITHOUT identifying a seat first. Used for 'Ghost Seat' creation.
        """
        kpts = person.keypoints if person.keypoints is not None else []
        bbox = person.bbox
        box_height = bbox[3] - bbox[1]
        box_width = bbox[2] - bbox[0]
        aspect_ratio = box_height / box_width
        
        # 1. Aspect Ratio Check: Sitting people are square-ish (AR 0.8 - 1.6)
        # Standing people are tall (AR > 2.0)
        if aspect_ratio > 2.0: return False # Definitely standing
        
        # 2. Keypoints Check (if available)
        if len(kpts) >= 17:
            # Check knee angles
            l_knee_angle = 180; r_knee_angle = 180
            if all(len(kpts[i]) > 2 and kpts[i][2] > 0.3 for i in [11, 13, 15]):
                l_knee_angle = self._calculate_angle(kpts[11], kpts[13], kpts[15])
            if all(len(kpts[i]) > 2 and kpts[i][2] > 0.3 for i in [12, 14, 16]):
                r_knee_angle = self._calculate_angle(kpts[12], kpts[14], kpts[16])
            
            # If knees are clearly bent (70-150 deg), they are sitting
            is_l_bent = 70 < l_knee_angle < 150
            is_r_bent = 70 < r_knee_angle < 150
            if is_l_bent or is_r_bent:
                return True

        # 3. Fallback: Compact Aspect Ratio (Square)
        # If no keypoints but the box is very square (1.0 - 1.4), infer sitting
        # This catches people working at desks where legs are hidden
        if 0.8 < aspect_ratio < 1.4:
            return True
            
        return False

    def calculate_posture_score(self, person: Person, overlap_score: float = 0.0) -> Tuple[bool, float]:
        """
        Refined Sitting Detection using Hip Height, Aspect Ratio, and Spatial Overlap.
        Returns: (is_sitting: bool, confidence: float)
        """
        kpts = person.keypoints if person.keypoints is not None else []
        bbox = person.bbox
        box_height = bbox[3] - bbox[1]
        box_width = bbox[2] - bbox[0]
        box_top = bbox[1]
        aspect_ratio = box_height / box_width
        
        # Defaults for when keypoints are missing or partially occluded
        l_knee_angle = 180
        r_knee_angle = 180
        hip_position_ratio = 0.5
        hip_count = 0

        # Attempt to get precise joint data if enough keypoints are present
        if len(kpts) >= 17:
            avg_hip_y = 0
            if len(kpts[11]) > 2 and kpts[11][2] > 0.3:
                avg_hip_y += kpts[11][1]; hip_count += 1
            if len(kpts[12]) > 2 and kpts[12][2] > 0.3:
                avg_hip_y += kpts[12][1]; hip_count += 1
            
            if hip_count > 0:
                avg_hip_y /= hip_count
                hip_position_ratio = (avg_hip_y - box_top) / box_height

            # Check Knee Angles (primary indicator)
            if all(len(kpts[i]) > 2 and kpts[i][2] > 0.3 for i in [11, 13, 15]):
                l_knee_angle = self._calculate_angle(kpts[11], kpts[13], kpts[15])
            if all(len(kpts[i]) > 2 and kpts[i][2] > 0.3 for i in [12, 14, 16]):
                r_knee_angle = self._calculate_angle(kpts[12], kpts[14], kpts[16])

        # Core Sitting Indicators
        # Sitting: Knee angle is typically 70-160 degrees. Standing is 170-180.
        is_l_bent = 45 < l_knee_angle < 160
        is_r_bent = 45 < r_knee_angle < 160
        is_hip_low = hip_position_ratio > 0.35 # Slightly more relaxed hip low check if legs are bent
        
        # CONFIRMED SITTING IF:
        # 1. Human Joint Logic: Either leg is significantly bent AND hips are low
        # 2. Geometry Logic: Aspect ratio is wide enough (not a vertical standing pillar)
        #    - INCLUSIVE: If keypoints are missing (hip_count==0), allow wider AR (1.7)
        ar_threshold = 1.70 if hip_count == 0 else 1.45
        is_wide_enough = aspect_ratio < ar_threshold

        is_sitting = ( (is_l_bent or is_r_bent) and is_hip_low ) or \
                     (is_l_bent and is_r_bent) or \
                     (is_wide_enough and overlap_score > 0.4)
        
        # REMOVED: Automatic sitting on high overlap (prone to people standing right behind chair)
        # if overlap_score > 0.5:
        #      is_sitting = True

        # Standing Prevention: strictly straight legs override detection
        # ONLY if hips are clearly high up (to avoid false standing while sitting tall)
        if hip_count > 0 and l_knee_angle > 170 and r_knee_angle > 170 and hip_position_ratio < 0.3:
            is_sitting = False

        # Throttled Debug Logging (Universal)
        if self._frame_count % 30 == 0:
            k_status = f"L:{l_knee_angle:.0f}°, R:{r_knee_angle:.0f}°" if len(kpts) >= 17 else "NO_POSE"
            print(f"[Posture Debug] [ID:{person.id}]: {k_status}, Hip:{hip_position_ratio:.2f}, AR:{aspect_ratio:.2f}, Overlap:{overlap_score:.2f} -> Sitting={is_sitting}")

        confidence = 0.0
        if is_sitting:
            confidence = 0.7 
            if is_l_bent and is_r_bent: confidence = 1.0
            if aspect_ratio < 1.2: confidence = 0.9
            if overlap_score > 0.7: confidence = max(confidence, 0.85)
        
        return is_sitting, confidence

    def calculate_overlap_score(self, polygon, person: Person):
        """Calculate overlap score between seat and person - SIMPLIFIED for better detection"""
        import cv2
        import numpy as np
        
        poly_np = np.array(polygon, dtype=np.int32)
        bx1, by1, bx2, by2 = person.bbox
        
        # Method 1: Check if person's bottom-center is in seat (most reliable for sitting)
        person_cx = (bx1 + bx2) / 2
        person_bottom = by2  # Bottom of bounding box
        person_bottom_center = (person_cx, person_bottom - (by2-by1)*0.1)  # Slightly up from bottom
        
        bottom_dist = cv2.pointPolygonTest(poly_np, (float(person_bottom_center[0]), float(person_bottom_center[1])), False)
        if bottom_dist >= 0:
            return 0.9  # High confidence - bottom is in seat
        
        # Method 2: Check if person center is in seat
        person_center = ((bx1 + bx2) / 2, (by1 + by2) / 2)
        center_dist = cv2.pointPolygonTest(poly_np, (float(person_center[0]), float(person_center[1])), False)
        if center_dist >= 0:
            return 0.7  # Good confidence - center in seat
        
        # Method 3: Calculate bounding box overlap percentage
        sx1, sy1 = np.min(poly_np, axis=0)
        sx2, sy2 = np.max(poly_np, axis=0)
        
        ix1, iy1 = max(sx1, bx1), max(sy1, by1)
        ix2, iy2 = min(sx2, bx2), min(sy2, by2)
        intersection = max(0, ix2 - ix1) * max(0, iy2 - iy1)
        person_area = (bx2 - bx1) * (by2 - by1)
        
        if person_area > 0:
            overlap_ratio = intersection / person_area
            if overlap_ratio > 0.25:  # Relaxed from 0.3
                return 0.6
            elif overlap_ratio > 0.10:  # Relaxed from 0.15
                return 0.4
        
        # Method 4: Check keypoints if available
        if person.keypoints is not None and len(person.keypoints) > 12:
            left_hip = person.keypoints[11] if len(person.keypoints) > 11 else None
            right_hip = person.keypoints[12] if len(person.keypoints) > 12 else None
            left_shoulder = person.keypoints[5] if len(person.keypoints) > 5 else None
            right_shoulder = person.keypoints[6] if len(person.keypoints) > 6 else None
            
            # Check if either hip is inside seat
            if left_hip is not None and len(left_hip) > 2 and left_hip[2] > 0.3:
                dist = cv2.pointPolygonTest(poly_np, (float(left_hip[0]), float(left_hip[1])), False)
                if dist >= 0:
                    return 1.0  # Perfect - hip inside seat!
            
            if right_hip is not None and len(right_hip) > 2 and right_hip[2] > 0.3:
                dist = cv2.pointPolygonTest(poly_np, (float(right_hip[0]), float(right_hip[1])), False)
                if dist >= 0:
                    return 1.0
            
            # Check if either shoulder is inside seat (New Requirement)
            if left_shoulder is not None and len(left_shoulder) > 2 and left_shoulder[2] > 0.3:
                dist = cv2.pointPolygonTest(poly_np, (float(left_shoulder[0]), float(left_shoulder[1])), False)
                if dist >= 0:
                    return 0.95 # High confidence - shoulder inside seat
            
            if right_shoulder is not None and len(right_shoulder) > 2 and right_shoulder[2] > 0.3:
                dist = cv2.pointPolygonTest(poly_np, (float(right_shoulder[0]), float(right_shoulder[1])), False)
                if dist >= 0:
                    return 0.95  
        
        # Method 5: Seat Coverage (New)
        # How much of the seat itself is covered by the person?
        # Use simple intersection / seat_area
        ix1, iy1 = max(sx1, bx1), max(sy1, by1)
        ix2, iy2 = min(sx2, bx2), min(sy2, by2)
        intersection = max(0, ix2 - ix1) * max(0, iy2 - iy1)
        seat_area = (sx2 - sx1) * (sy2 - sy1)
        
        if seat_area > 0:
            coverage = intersection / seat_area
            if coverage > 0.4: # Relaxed from 0.5
                return 0.8
        
        return 0.0  # No overlap detected

    def update_seat_state(self, seat: Seat, tracked_people: List[Person], current_time: float, motion_score: float = 0):
        """
        Core logic to update seat occupancy using time-based tracking and motion heatmaps.
        Handles: Verify threshold (5s), Occlusion patience (10s), and Motion-based persistence.
        """
        import cv2
        import numpy as np
        
        self._frame_count += 1
        best_match_person = None
        max_overlap = 0
        poly_np = np.array(seat.polygon, dtype=np.int32)
        seat.last_motion_score = motion_score # Store for visualization
        
        # Determine seat bbox for fast IOU check
        sx1, sy1 = np.min(poly_np, axis=0)
        sx2, sy2 = np.max(poly_np, axis=0)
        
        found_overlap = False
        for person in tracked_people:
            px1, py1, px2, py2 = person.bbox
            
            # 1. Check physical center overlap
            pcx, pcy = (px1 + px2) / 2, (py1 + py2) / 2
            center_inside = cv2.pointPolygonTest(poly_np, (float(pcx), float(pcy)), False) >= 0
            # Simple overlap check - if person bbox overlaps seat bbox by ANY amount
            ix1, iy1 = max(sx1, px1), max(sy1, py1)
            ix2, iy2 = min(sx2, px2), min(sy2, py2)
            intersection_area = max(0, ix2 - ix1) * max(0, iy2 - iy1)
            
            # Check if ANY intersection exists OR if person center is inside
            if intersection_area > 0 or center_inside:
                overlap = self.calculate_overlap_score(seat.polygon, person)
                
                # New: "Behind chair" rejection logic
                # Compare person bottom Y to seat bottom Y
                # If person bottom is in the upper half of the seat polygon, they are behind.
                p_bottom = py2
                s_bottom = sy2
                s_top = sy1
                seat_height = s_bottom - s_top
                
                # If person feet are in the top 30% of the seat's vertical span, they are likely behind it.
                is_behind = p_bottom < (s_top + 0.5 * seat_height)
                
                # STRICTOR CHECK: Is the person actually sitting?
                is_sitting, posture_conf = self.calculate_posture_score(person, overlap)
                
                if is_sitting and overlap > 0.25 and not is_behind:
                    if overlap > max_overlap:
                        max_overlap = overlap
                        best_match_person = person
                        found_overlap = True
                else:
                    # Detailed Debug: Why was this person rejected?
                    if overlap > 0.05 and self._frame_count % 30 == 0:
                        reason = "BEHIND" if is_behind else ("LOW_OVERLAP" if overlap <= 0.25 else "NOT_SITTING")
                        print(f"[REJECT] Seat {seat.id} rejection: Reason={reason}, Overlap={overlap:.2f}, Sitting={is_sitting}")
        
        if found_overlap:
            seat.last_occupied_time = current_time
            seat.occlusion_start_time = 0 
            
            # Debug: Show overlap detection
            if seat.status == OccupancyStatus.AVAILABLE:
                print(f"[CHECKING] Seat {seat.id}: Person {best_match_person.id} detected as SITTING (overlap={max_overlap:.2f})")
            
            if seat.status == OccupancyStatus.AVAILABLE:
                seat.status = OccupancyStatus.VERIFYING
                seat.occupancy_start_time = current_time
                seat.verification_start_time = current_time
                seat.occupant_id = best_match_person.id
            elif seat.status == OccupancyStatus.VERIFYING:
                seat.overlap_duration = current_time - seat.occupancy_start_time
                if seat.overlap_duration >= self.MIN_OVERLAP_DURATION:
                    # Final check before confirmation
                    is_sitting, _ = self.calculate_posture_score(best_match_person, max_overlap)
                    if is_sitting:
                        seat.status = OccupancyStatus.OCCUPIED
                        seat.session_duration = seat.overlap_duration
                        print(f"[SUCCESS] Seat {seat.id}: CONFIRMED OCCUPIED (sitting confirmed)")
                    else:
                        # Person standing up or moved? Reset duration or stay verifying
                        pass
                seat.verification_start_time = current_time
            elif seat.status == OccupancyStatus.OCCUPIED or seat.status == OccupancyStatus.OCCLUDED:
                # Continuously update session duration while occupied
                seat.session_duration = current_time - seat.occupancy_start_time
                seat.last_occupied_time = current_time
                seat.occupant_id = best_match_person.id
                
                # Re-verify sitting to maintain OCCUPIED status
                is_sitting, _ = self.calculate_posture_score(best_match_person, max_overlap)
                seat.verification_start_time = current_time
                
                # If was occluded, recover to occupied
                if seat.status == OccupancyStatus.OCCLUDED:
                    seat.status = OccupancyStatus.OCCUPIED
                    seat.occlusion_start_time = 0

        else:
            # NO PERSON DETECTED IN SEAT (Potential exit or occlusion)
            # INCLUSIVE PERSISTENCE: If seat was occupied and we see MOTION, hold the status
            is_moving = motion_score > 0.05
            
            if seat.status == OccupancyStatus.OCCUPIED:
                # Check if we should hold due to motion (e.g. clothing-related detection failure)
                if is_moving:
                    # Still see activity, don't drop to Occluded immediately
                    # We just update the 'occupied' time to prevent timing out
                    seat.last_occupied_time = current_time
                else:
                    # No motion and no person -> Start Occlusion patience
                    seat.status = OccupancyStatus.OCCLUDED
                    seat.occlusion_start_time = current_time
            
            elif seat.status == OccupancyStatus.OCCLUDED:
                # Check for timeout or motion recovery
                patience = self.OCCLUSION_PATIENCE
                # NEW: If there is motion, double the occlusion patience (clothing/flicker protection)
                if is_moving: patience *= 2
                
                if current_time - seat.occlusion_start_time > patience:
                    # TRULY EMPTY
                    seat.status = OccupancyStatus.AVAILABLE
                    seat.occupant_id = None
                    seat.session_duration = 0
            
            elif seat.status == OccupancyStatus.VERIFYING:
                # Lost them during verification -> Reset
                seat.status = OccupancyStatus.AVAILABLE
                seat.verification_start_time = 0
                seat.overlap_duration = 0
                seat.session_duration = 0
