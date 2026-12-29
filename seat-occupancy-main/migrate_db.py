import sqlite3
import os

db_path = r'c:\Users\gayat\.gemini\antigravity\scratch\seat_occupancy_system\occupancy.db'

def migrate_db():
    print(f"Migrating database at: {db_path}")
    if not os.path.exists(db_path):
        print("Database not found. No migration needed.")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if video_id column already exists
        cursor.execute("PRAGMA table_info(occupancy_logs)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'video_id' not in columns:
            print("Adding 'video_id' column to occupancy_logs...")
            cursor.execute("ALTER TABLE occupancy_logs ADD COLUMN video_id VARCHAR")
            conn.commit()
            print("✓ SUCCESS: Migration complete.")
        else:
            print("✓ Column 'video_id' already exists.")
            
        conn.close()
    except Exception as e:
        print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate_db()
