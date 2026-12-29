import sys
import os

# Add the project directory to sys.path
sys.path.append(r'c:\Users\gayat\.gemini\antigravity\scratch\seat_occupancy_system')

from backend.core.logic import SeatOccupancyLogic, Person, Seat, OccupancyStatus
import time

def test_logic():
    logic = SeatOccupancyLogic()
    
    # Define a seat polygon: (100, 100) to (400, 400)
    seat_polygon = [(100, 100), (400, 100), (400, 400), (100, 400)]
    seat = Seat(id="test_seat", polygon=seat_polygon)
    
    print("\n--- Starting Verification Tests ---")

    # Case 1: Sitting Person (Expected: transition to VERIFYING)
    # Bbox: (150, 200, 350, 390) -> AR=190/200=0.95, feet at 390 (bottom)
    sitting_person = Person(
        id=1,
        bbox=(150, 200, 350, 390),
        keypoints=[(0,0,0)]*17,
        confidence=0.9
    )
    # Give some knee/hip data for sitting
    sitting_person.keypoints[11] = (250, 300, 0.9) # hip
    sitting_person.keypoints[13] = (200, 350, 0.9) # knee bent
    sitting_person.keypoints[15] = (220, 390, 0.9) # ankle

    # Case 2: Person walking behind (Expected: stay AVAILABLE)
    # Feet (bottom y) must be above seat's bottom area check.
    # Seat vertical range 100-400. Center is 250.
    # Feet at 220 < 250.
    behind_person = Person(
        id=2,
        bbox=(200, 50, 300, 220), 
        keypoints=[(0,0,0)]*17,
        confidence=0.9
    )

    # Case 3: Standing Person (Expected: stay AVAILABLE)
    # Large vertical box, AR > 1.45
    standing_person = Person(
        id=3,
        bbox=(200, 50, 300, 450), # AR = 400/100 = 4.0
        keypoints=[(0,0,0.9)]*17,
        confidence=0.9
    )
    # Explicitly straight legs
    standing_person.keypoints[11] = (250, 100, 0.9) # hip
    standing_person.keypoints[13] = (250, 250, 0.9) # knee
    standing_person.keypoints[15] = (250, 450, 0.9) # ankle

    curr_time = time.time()
    
    print("\nDEBUG: Running Case 1 (Sitting)")
    logic.update_seat_state(seat, [sitting_person], curr_time)
    print(f"RESULT Case 1 status: {seat.status}")

    seat.status = OccupancyStatus.AVAILABLE
    print("\nDEBUG: Running Case 2 (Behind)")
    logic.update_seat_state(seat, [behind_person], curr_time)
    print(f"RESULT Case 2 status: {seat.status}")

    seat.status = OccupancyStatus.AVAILABLE
    print("\nDEBUG: Running Case 3 (Standing Tall)")
    logic.update_seat_state(seat, [standing_person], curr_time)
    print(f"RESULT Case 3 status: {seat.status}")

    # Case 4: Obscured Pose (Hijab/Clothing simulation)
    # No joint data (kpts=None), but AR is sitting and high overlap.
    obscured_person = Person(
        id=4,
        bbox=(150, 200, 350, 390),
        keypoints=None,
        confidence=0.9
    )
    seat.status = OccupancyStatus.AVAILABLE
    print("\nDEBUG: Running Case 4 (Obscured Pose - Hijab)")
    logic.update_seat_state(seat, [obscured_person], curr_time)
    print(f"RESULT Case 4 status: {seat.status} (Expected: VERIFYING)")

if __name__ == "__main__":
    test_logic()
