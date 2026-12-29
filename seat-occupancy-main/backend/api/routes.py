from fastapi import APIRouter, UploadFile, File, HTTPException, Response, Query, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import os
import shutil
from backend.core.engine import VideoProcessor
from backend.core.logic import OccupancyStatus
from datetime import datetime
from backend.db.database import SessionLocal
from backend.db.models import OccupancyLog, DailyStats, Workspace, User
from sqlalchemy import func
import hashlib

class UserCreate(BaseModel):
    username: str
    password: str

router = APIRouter()
video_processor = VideoProcessor()
video_processor.start()

# --- Mock Data Models ---
class SeatStatus(BaseModel):
    seat_id: str
    status: str
    person_id: Optional[int] = None
    duration: int = 0

class AnalyticsData(BaseModel):
    total_seats: int
    occupied_count: int
    data_points: List[Dict]

@router.post("/api/register")
def register(user: UserCreate):
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == user.username).first()
        if existing:
            raise HTTPException(status_code=400, detail="Username already registered")
        hashed_pw = hashlib.sha256(user.password.encode()).hexdigest()
        new_user = User(username=user.username, password_hash=hashed_pw)
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return {"user_id": new_user.id, "username": new_user.username}
    finally:
        db.close()

@router.post("/api/login")
def login(user: UserCreate):
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.username == user.username).first()
        if not db_user or db_user.password_hash != hashlib.sha256(user.password.encode()).hexdigest():
            raise HTTPException(status_code=401, detail="Invalid username or password")
        return {"token": str(db_user.id), "user_id": db_user.id, "username": db_user.username}
    finally:
        db.close()

@router.get("/api/seats", response_model=List[SeatStatus])
def get_seats():
    """Get real-time status of all seats from the engine."""
    try:
        result = []
        current_time = 0 
        # Read from processor seats with lock to prevent race conditions
        with video_processor.lock:
            seat_snapshot = list(video_processor.seats)

        for seat in seat_snapshot:
            # Determine duration based on status
            if seat.status == OccupancyStatus.OCCUPIED or seat.status == OccupancyStatus.OCCLUDED:
                duration_val = int(seat.session_duration)
            else:
                duration_val = int(seat.overlap_duration)
            
            result.append(SeatStatus(
                seat_id=seat.id,
                status=seat.status.value,
                person_id=seat.occupant_id,
                duration=duration_val
            ))
        return result
    except Exception as e:
        import traceback
        print(f"ERROR in get_seats: {e}")
        traceback.print_exc()
        raise


@router.get("/api/analytics")
def get_analytics(workspace_id: int = Query(None)):
    db = SessionLocal()
    try:
        # Determine which workspace to filter by
        active_ws_id = workspace_id if workspace_id else video_processor.workspace_id
        
        # Real-time Stats with lock
        with video_processor.lock:
            seat_list = list(video_processor.seats)
        
        total_seats = len(seat_list)
        current_occupied = len([s for s in seat_list if s.status.name == 'OCCUPIED'])
        
        # Session durations from DB - FILTERED BY WORKSPACE
        query = db.query(
            OccupancyLog.seat_id,
            func.sum(OccupancyLog.duration_seconds).label("total_duration"),
            func.count(OccupancyLog.id).label("session_count")
        )
        
        if active_ws_id:
            query = query.filter(OccupancyLog.workspace_id == active_ws_id)
        else:
            # Fallback to current video_id if no workspace yet
            query = query.filter(OccupancyLog.video_id == video_processor.video_id)
            
        stats = query.group_by(OccupancyLog.seat_id).all()

        stats_dict = {s.seat_id: s.total_duration or 0 for s in stats}
        counts_dict = {s.seat_id: s.session_count for s in stats}

        # Add LIVE durations for currently occupied seats
        for seat in seat_list:
            if seat.status == OccupancyStatus.OCCUPIED or seat.status == OccupancyStatus.OCCLUDED:
                live_duration = seat.session_duration
                if seat.id in stats_dict:
                    stats_dict[seat.id] += live_duration
                    # Session count already incremented when it started logging
                else:
                    stats_dict[seat.id] = live_duration
                    counts_dict[seat.id] = 1

        seat_stats = []
        for seat_id in sorted(stats_dict.keys()):
            seat_stats.append({
                "seat_id": seat_id,
                "total_minutes": round(stats_dict[seat_id] / 60, 2),
                "sessions": counts_dict.get(seat_id, 0)
            })

        # Recent Activity - FILTERED BY WORKSPACE
        log_query = db.query(OccupancyLog)
        if active_ws_id:
            log_query = log_query.filter(OccupancyLog.workspace_id == active_ws_id)
        else:
            log_query = log_query.filter(OccupancyLog.video_id == video_processor.video_id)
            
        logs = log_query.order_by(OccupancyLog.start_time.desc()).limit(10).all()
        recent_activity = []
        for log in logs:
            recent_activity.append({
                "time": log.start_time.strftime("%H:%M:%S"),
                "seat_id": log.seat_id,
                "duration": round(log.duration_seconds / 60, 2) if log.duration_seconds else 0,
                "status": "Completed" if log.end_time else "In Progress"
            })

        return {
            "total_seats": total_seats,
            "occupied_count": current_occupied,
            "video_id": video_processor.video_id,
            "seat_stats": seat_stats,
            "recent_activity": recent_activity
        }
    finally:
        db.close()

@router.post("/api/upload_video")
def upload_video(file: UploadFile = File(...), user_id: Optional[int] = Query(None)):
    """Upload CCTV footage and start processing it."""
    try:
        print(f"Receiving file: {file.filename}")
        file_location = f"temp_{file.filename}"
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
        
        abs_path = os.path.abspath(file_location)
        print(f"File saved to: {abs_path}")

        # Generate a unique video_id for this session
        video_id = f"{file.filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        db = SessionLocal()
        try:
            # Automatic Workspace Naming: Workspace 1, Workspace 2...
            ws_count = db.query(Workspace).filter(Workspace.user_id == user_id).count() if user_id else db.query(Workspace).count()
            ws_name = f"Workspace {ws_count + 1}"
            
            new_ws = Workspace(name=ws_name, video_id=video_id, user_id=user_id)
            db.add(new_ws)
            db.commit()
            db.refresh(new_ws)
            
            # Switch engine source
            video_processor.set_source(abs_path, video_id=video_id, workspace_id=new_ws.id)
            
            return {
                "info": f"Processing started for '{file.filename}'", 
                "video_id": video_id,
                "workspace": ws_name
            }
        finally:
            db.close()
    except Exception as e:
        print(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/reset_live")
def reset_live():
    """Switch input back to live camera (Source 0)."""
    try:
        video_processor.set_source(0, video_id="live", workspace_id=None)
        return {"info": "Switched to Live Camera Feed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/workspaces")
def get_workspaces(user_id: int = Query(None)):
    db = SessionLocal()
    try:
        if user_id is not None:
            workspaces = db.query(Workspace).filter(Workspace.user_id == user_id).order_by(Workspace.id.desc()).all()
        else:
            workspaces = db.query(Workspace).order_by(Workspace.id.desc()).all()
        return [{"id": w.id, "name": w.name} for w in workspaces]
    finally:
        db.close()

@router.delete("/api/workspaces/{workspace_id}")
def delete_workspace(workspace_id: int):
    """Deletes a specific workspace and its seat logs."""
    db = SessionLocal()
    try:
        # Delete logs first
        db.query(OccupancyLog).filter(OccupancyLog.workspace_id == workspace_id).delete()
        # Delete workspace
        db.query(Workspace).filter(Workspace.id == workspace_id).delete()
        db.commit()
        return {"info": "Workspace deleted successfully."}
    finally:
        db.close()

@router.delete("/api/workspaces")
def clear_all_workspaces():
    """Wipes all historical data."""
    db = SessionLocal()
    try:
        db.query(OccupancyLog).delete()
        db.query(Workspace).delete()
        db.commit()
        return {"info": "All workspace data cleared."}
    finally:
        db.close()

@router.get("/api/video_feed")
def video_feed():
    """MJPEG Streaming Endpoint"""
    return StreamingResponse(
        video_processor.generate_frames(), 
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

@router.get("/api/status")
def get_status():
    """Check if video processing is complete and return progress."""
    total = video_processor.total_frames
    
    # Use current_idx as the source of truth for processed frames
    processed = 0
    if hasattr(video_processor, 'current_idx'):
        processed = video_processor.current_idx
    elif video_processor.processing_complete:
        processed = total

    return {
        "running": video_processor.running,
        "processing_complete": video_processor.processing_complete,
        "processed_frames": processed,
        "total_frames": total,
        "progress": round((processed / total * 100), 1) if total > 0 else 0
    }

class SnapshotRequest(BaseModel):
    video_id: str
    timestamp_str: str

@router.post("/api/snapshot")
def get_snapshot(req: SnapshotRequest):
    import cv2
    import base64
    from datetime import datetime
    
    try:
        t = datetime.strptime(req.timestamp_str, "%H:%M:%S")
        target_seconds = t.hour * 3600 + t.minute * 60 + t.second
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid time format. Use HH:MM:SS")
        
    if not video_processor.source or not os.path.exists(video_processor.source):
        raise HTTPException(status_code=404, detail="No active video source to snapshot")
        
    cap = cv2.VideoCapture(video_processor.source)
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0: fps = 25
    target_frame_idx = int(target_seconds * fps)
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame_idx)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        raise HTTPException(status_code=400, detail="Timestamp out of bounds")
        
    frame = cv2.resize(frame, (640, 360))
    people, chairs = video_processor.run_yolo_inference(frame, detect_chairs=True)
    
    total_seats = len(chairs)
    occupied_count = 0
    
    for c in chairs:
        is_occupied = False
        import numpy as np
        c_poly = c.polygon if hasattr(c, 'polygon') else c
        for p in people:
            p_poly = [(p.bbox[0], p.bbox[1]), (p.bbox[2], p.bbox[1]), (p.bbox[2], p.bbox[3]), (p.bbox[0], p.bbox[3])]
            if video_processor._calculate_iou(c_poly, p_poly) > 0.2:
                is_occupied = True
                break
        
        color = (0, 0, 255) if is_occupied else (0, 255, 0)
        cv2.rectangle(frame, c_poly[0], c_poly[2], color, 2)
        if is_occupied:
            occupied_count += 1
            
    _, buffer = cv2.imencode('.jpg', frame)
    img_b64 = base64.b64encode(buffer).decode('utf-8')
    
    return {
        "total_seats": total_seats,
        "occupied_count": occupied_count,
        "empty_count": total_seats - occupied_count,
        "image_data": f"data:image/jpeg;base64,{img_b64}"
    }

@router.get("/api/download_csv")
def download_csv():
    """Download the occupancy CSV log."""
    csv_path = video_processor.csv_path
    if not os.path.exists(csv_path):
        raise HTTPException(status_code=404, detail="CSV log not found.")
    
    from fastapi.responses import FileResponse
    return FileResponse(csv_path, media_type='text/csv', filename="occupancy_report.csv")

@router.get("/api/download_recording")
def download_recording():
    """Download the processed video recording."""
    recording_path = video_processor.recording_path
    if not os.path.exists(recording_path):
        raise HTTPException(status_code=404, detail="Recording not found. Process a video first.")
    
    from fastapi.responses import FileResponse
    return FileResponse(recording_path, media_type='video/mp4', filename="processed_recording.mp4")
