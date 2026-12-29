
import time
import sys
from backend.core.logic import SeatOccupancyLogic, Seat, Person, OccupancyStatus

# Redirect output to file
original_stdout = sys.stdout
with open('verify_output.txt', 'w', encoding='utf-8') as f:
    sys.stdout = f
    
    def test_overlap_scoring():
        print("Testing Overlap Scoring Improvement...")
        logic = SeatOccupancyLogic()
        seat_poly = [(100, 100), (200, 100), (200, 200), (100, 200)]
        person1 = Person(id=1, bbox=(120, 120, 180, 180), keypoints=[], confidence=1.0)
        score1 = logic.calculate_overlap_score(seat_poly, person1)
        print(f"Case 1 (Center + Bottom in): {score1} (Expected 0.9 or 0.7)")
        
    def test_posture_scoring():
        print("\nTesting Posture Scoring Logic...")
        logic = SeatOccupancyLogic()
        dummy_kpts = [[0, 0, 0]] * 17
        
        # Case 1: Sitting Person (Wide box, low hips)
        kpts_sitting = list(dummy_kpts)
        kpts_sitting[11] = [140, 160, 0.9]
        kpts_sitting[12] = [160, 160, 0.9]
        person_sitting = Person(id=1, bbox=(100, 100, 200, 180), keypoints=kpts_sitting, confidence=1.0)
        is_sit1, conf1 = logic.calculate_posture_score(person_sitting)
        print(f"Case 1 (Sitting): is_sitting={is_sit1}, conf={conf1:.2f} (Expected True)")

        # Case 2: Standing Person (Tall box, high hips)
        kpts_standing = list(dummy_kpts)
        kpts_standing[11] = [115, 200, 0.9]
        kpts_standing[12] = [125, 200, 0.9]
        person_standing = Person(id=2, bbox=(100, 100, 140, 300), keypoints=kpts_standing, confidence=1.0)
        is_sit2, conf2 = logic.calculate_posture_score(person_standing)
        print(f"Case 2 (Standing): is_sitting={is_sit2}, conf={conf2:.2f} (Expected False)")

    def test_stricter_occupancy():
        print("\nTesting Stricter Occupancy State Transitions...")
        logic = SeatOccupancyLogic()
        seat = Seat(id="seat_1", polygon=[(100, 100), (200, 100), (200, 200), (100, 200)])
        current_time = 1000.0 # Static time for test
        
        dummy_kpts = [[0, 0, 0]] * 17
        
        # 1. Standing person overlaps seat
        kpts_standing = list(dummy_kpts)
        kpts_standing[11] = [115, 200, 0.9]
        person_standing = Person(id=2, bbox=(100, 100, 140, 300), keypoints=kpts_standing, confidence=1.0)
        logic.update_seat_state(seat, [person_standing], current_time)
        print(f"Standing Person Overlap: Status={seat.status.value} (Expected AVAILABLE)")
        
        # 2. Sitting person overlaps seat
        kpts_sitting = list(dummy_kpts)
        kpts_sitting[11] = [140, 160, 0.9]
        person_sitting = Person(id=1, bbox=(100, 100, 200, 180), keypoints=kpts_sitting, confidence=1.0)
        logic.update_seat_state(seat, [person_sitting], current_time)
        print(f"Sitting Person Overlap: Status={seat.status.value} (Expected VERIFYING)")
        
        # 3. Confirm occupancy after 1s
        logic.update_seat_state(seat, [person_sitting], current_time + 1.0)
        print(f"After 1s Sitting: Status={seat.status.value} (Expected OCCUPIED)")

    test_overlap_scoring()
    test_posture_scoring()
    test_stricter_occupancy()
    
sys.stdout = original_stdout
print("Verification complete. Results written to verify_output.txt")
