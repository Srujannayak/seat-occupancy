import sqlite3
import os

db_path = r'c:\Users\gayat\.gemini\antigravity\scratch\seat_occupancy_system\occupancy.db'

def migrate():
    print(f"Migrating database at: {db_path}")
    if not os.path.exists(db_path):
        print("Database not found. Nothing to migrate.")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. Create workspaces table
        print("Creating 'workspaces' table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workspaces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                video_id TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 2. Add workspace_id to occupancy_logs
        cursor.execute("PRAGMA table_info(occupancy_logs)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'workspace_id' not in columns:
            print("Adding 'workspace_id' column to occupancy_logs...")
            cursor.execute("ALTER TABLE occupancy_logs ADD COLUMN workspace_id INTEGER REFERENCES workspaces(id)")
            
        conn.commit()
        print("✓ SUCCESS: Migration complete.")
        conn.close()
    except Exception as e:
        print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate()
