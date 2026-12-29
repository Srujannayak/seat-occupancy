import sqlite3
import os

db_path = r'c:\Users\gayat\.gemini\antigravity\scratch\seat_occupancy_system\occupancy.db'

def verify_video_id():
    print(f"Checking database at: {db_path}")
    if not os.path.exists(db_path):
        print("Database not found. It will be created when the app runs.")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if video_id column exists
        cursor.execute("PRAGMA table_info(occupancy_logs)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'video_id' in columns:
            print("✓ SUCCESS: 'video_id' column found in occupancy_logs table.")
        else:
            print("✗ FAILURE: 'video_id' column NOT found in occupancy_logs table.")
            print(f"Current columns: {columns}")
            
        conn.close()
    except Exception as e:
        print(f"Error checking database: {e}")

if __name__ == "__main__":
    verify_video_id()
