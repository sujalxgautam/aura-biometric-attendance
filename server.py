import base64
from fastapi import FastAPI, HTTPException
import numpy as np
import cv2
import uvicorn
from pydantic import BaseModel

# Import our upgraded components
from database import AttendanceDatabase
from ai_engine import AuraAIEngine

app = FastAPI(title="AURA // Enterprise AI Attendance Server")

# Instantiate Core Singletons
db = AttendanceDatabase()
ai_engine = AuraAIEngine()

# Optimal ArcFace Vector Similarity Match Threshold (0.40 - 0.50 is industry standard)
MATCH_THRESHOLD = 0.45

# Unified, strict network schemas matching our color pipeline
class RegisterRequest(BaseModel):
    name: str
    frame_b64: str

class RecognizeRequest(BaseModel):
    frame_b64: str

def b64_to_color_matrix(b64_str):
    """Decodes base64 payload strings back into full BGR Color Matrices for AI Processing."""
    try:
        if "," in b64_str:
            b64_str = b64_str.split(",")[1]
        img_bytes = base64.b64decode(b64_str)
        np_arr = np.frombuffer(img_bytes, dtype=np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR) # Keep native BGR colorspace for InsightFace
        return frame
    except Exception:
        return None

@app.post("/api/v1/register")
def register_employee(data: RegisterRequest):
    frame = b64_to_color_matrix(data.frame_b64)
    if frame is None:
        raise HTTPException(status_code=400, detail="Malformed image data payload.")
    
    # Extract the 512-D float vector using ArcFace
    faces = ai_engine.extract_face_embeddings(frame)
    if len(faces) == 0:
        raise HTTPException(status_code=422, detail="AI Error: No face detected in frame.")
    if len(faces) > 1:
        raise HTTPException(status_code=422, detail="AI Error: Multiple faces detected.")
    
    _, embedding = faces[0]
    
    # Commit user vector to the database matrix
    success, message = db.register_user(data.name, embedding)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    
    return {"status": "success", "message": message}

@app.post("/api/v1/verify")
def verify_employee(data: RecognizeRequest):
    frame = b64_to_color_matrix(data.frame_b64)
    if frame is None:
        raise HTTPException(status_code=400, detail="Malformed image data payload.")
    
    # Extract embedding from incoming live stream frame
    live_faces = ai_engine.extract_face_embeddings(frame)
    if len(live_faces) == 0:
        return {"name": "Unknown", "confidence": 0.0, "logged_now": False, "status": "unrecognized"}
        
    _, live_embedding = live_faces[0]
    
    # Scan across your vector space database
    known_records = db.fetch_all_vectors()
    
    best_match_name = "Unknown"
    highest_score = -1.0
    
    # Calculate cosine similarity distances across all stored vectors
    for record in known_records:
        score = ai_engine.compute_similarity(live_embedding, record["embedding"])
        if score > highest_score:
            highest_score = score
            if score >= MATCH_THRESHOLD:
                best_match_name = record["name"]
                
    if highest_score >= MATCH_THRESHOLD:
        # Pass name to secure relational log table
        is_new_log = db.log_attendance(best_match_name)
        return {
            "name": best_match_name,
            "confidence": round(highest_score, 2),
            "logged_now": is_new_log,
            "status": "authenticated"
        }
        
    return {"name": "Unknown", "confidence": round(highest_score, 2), "logged_now": False, "status": "unrecognized"}

@app.get("/api/v1/logs")
def get_attendance_logs():
    """Fetches the 10 most recent verified check-ins from the ledger."""
    import sqlite3
    conn = sqlite3.connect(db.db_path)
    cursor = conn.cursor()
    
    # Relational join to pull name alongside the timestamp string
    cursor.execute("""
        SELECT u.name, a.timestamp 
        FROM attendance a
        JOIN users u ON a.user_id = u.id
        ORDER BY a.id DESC 
        LIMIT 10
    """)
    rows = cursor.fetchall()
    conn.close()
    
    log_list = [{"name": row[0], "time": row[1].split(" ")[1]} for row in rows]
    return {"logs": log_list}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)