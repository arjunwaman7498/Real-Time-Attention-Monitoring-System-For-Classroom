from flask import Flask, jsonify, Response, request
from flask_cors import CORS
import cv2
import numpy as np
import mediapipe as mp
import joblib
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort
import time
import csv
import pandas as pd
import os

app = Flask(__name__)
CORS(app)

# ---------------- 1. MODELS & CONFIG ----------------
yolo_model = YOLO("yolov8n.pt")

try:
    ml_model = joblib.load("attention_model.pkl")
    print("✅ ML Model loaded.")
except:
    ml_model = None
    print("⚠️ ML Model not found. Using Fallback.")

# n_init=3: Confirm face existence for 3 frames before giving an ID
tracker = DeepSort(max_age=30, n_init=3, nms_max_overlap=1.0)

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

# ---------------- 2. GLOBAL STATE ----------------
video_source = 0
current_data = {}      # Real-time state for React
last_save_time = 0     # For CSV throttling
id_map = {}            # Maps DeepSort IDs to 1, 2, 3...
next_serial_id = 1     # Counter for Serial IDs

# ---------------- 3. MATH HELPERS ----------------
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

def eye_ratio(landmarks, indices, w, h):
    pts = [(int(landmarks[i].x * w), int(landmarks[i].y * h)) for i in indices]
    v1 = np.linalg.norm(np.array(pts[1]) - np.array(pts[5]))
    v2 = np.linalg.norm(np.array(pts[2]) - np.array(pts[4]))
    h1 = np.linalg.norm(np.array(pts[0]) - np.array(pts[3]))
    return (v1 + v2) / (2 * h1 + 1e-6)

def mouth_ratio(landmarks, w, h):
    top = np.array([landmarks[13].x * w, landmarks[13].y * h])
    bottom = np.array([landmarks[14].x * w, landmarks[14].y * h])
    left = np.array([landmarks[78].x * w, landmarks[78].y * h])
    right = np.array([landmarks[308].x * w, landmarks[308].y * h])
    return np.linalg.norm(top - bottom) / (np.linalg.norm(left - right) + 1e-6)

# ---------------- 4. DATA PERSISTENCE ----------------
def save_to_csv(entry, mode):
    file_name = f"{mode}_data.csv"
    file_exists = os.path.exists(file_name)
    with open(file_name, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=entry.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(entry)

# ---------------- 5. API ROUTES ----------------

@app.route("/session_report")
def session_report():
    """Generates a summary report grouped by Student ID from the CSV"""
    mode = request.args.get("mode", "live")
    file_name = f"{mode}_data.csv"

    if not os.path.exists(file_name):
        return jsonify({"error": "No data found. Please start the monitoring first."})

    try:
        df = pd.read_csv(file_name)
        
        # Check if the dataframe is empty or missing the required column
        if df.empty:
            return jsonify({"error": "The session file is empty."})
        
        if 'attention' not in df.columns:
            return jsonify({"error": "Data format error: 'attention' column missing. Clear history and try again."})

        # Convert student_id to int to ensure clean grouping
        df['student_id'] = df['student_id'].astype(int)

        # Grouping logic: Calculate avg attention per student
        # We use .agg to get the count of logs, sum of attention, and time range
        report = df.groupby('student_id').agg({
            'attention': ['count', 'sum'],
            'time': ['min', 'max']
        })

        # Flatten the MultiIndex columns created by .agg
        report.columns = ['total_logs', 'attentive_logs', 'start_time', 'end_time']
        
        # Calculate the percentage score
        report['score'] = (report['attentive_logs'] / report['total_logs'] * 100).round(1)
        
        # Assign a performance status
        def get_status(s):
            if s > 80: return "Excellent"
            if s > 50: return "Average"
            return "Distracted"
            
        report['status'] = report['score'].apply(get_status)
        
        # Return as a list of dictionaries for React
        return jsonify(report.reset_index().to_dict(orient='records'))

    except Exception as e:
        print(f"Report Error: {str(e)}") # This shows in your terminal
        return jsonify({"error": f"Failed to process report: {str(e)}"})

        # Grouping logic: Calculate avg attention per student
        report = df.groupby('student_id').agg({
            'attention': ['count', 'sum'],
            'time': ['min', 'max']
        })
        report.columns = ['total_logs', 'attentive_logs', 'start_time', 'end_time']
        report['score'] = (report['attentive_logs'] / report['total_logs'] * 100).round(1)
        report['status'] = report['score'].apply(lambda x: "Excellent" if x > 80 else "Average" if x > 50 else "Distracted")
        
        return jsonify(report.reset_index().to_dict(orient='records'))
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/analytics")
def analytics():
    """Provides high-level totals for the Pie Chart"""
    mode = request.args.get("mode", "live")
    file_name = f"{mode}_data.csv"
    if not os.path.exists(file_name): return jsonify({"error": "No data"})
    try:
        df = pd.read_csv(file_name)
        total = len(df)
        attentive = len(df[df["attention"] == 1])
        return jsonify({
            "total": total, "attentive": attentive, "not_attentive": total - attentive,
            "att_percent": round((attentive/total)*100, 1) if total else 0
        })
    except: return jsonify({"error": "Processing error"})

@app.route("/clear_data", methods=["POST"])
def clear_data():
    global current_data, id_map, next_serial_id
    if os.path.exists("live_data.csv"): os.remove("live_data.csv")
    if os.path.exists("recorded_data.csv"): os.remove("recorded_data.csv")
    current_data = {}; id_map = {}; next_serial_id = 1
    return {"message": "Data Reset"}

@app.route("/data")
def get_data():
    return jsonify(list(current_data.values()))

@app.route("/alerts")
def get_alerts():
    return jsonify([d for d in current_data.values() if d["status"] == "Not Attentive"])

# ---------------- 6. VIDEO PROCESSING ----------------
def generate_frames():
    global video_source, current_data, last_save_time, id_map, next_serial_id
    cap = cv2.VideoCapture(video_source)
    mode = "live" if video_source == 0 else "recorded"

    while True:
        success, frame = cap.read()
        if not success:
            if mode == "recorded": cap.set(cv2.CAP_PROP_POS_FRAMES, 0); continue
            break

        frame = cv2.resize(frame, (800, 600))
        results = yolo_model(frame, verbose=False, classes=[0], conf=0.6)
        
        detections = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                detections.append(([x1, y1, x2-x1, y2-y1], conf, 'student'))

        tracks = tracker.update_tracks(detections, frame=frame)
        active_count = 0

        for track in tracks:
            if not track.is_confirmed() or track.time_since_update > 1:
                continue

            active_count += 1
            raw_id = track.track_id
            if raw_id not in id_map:
                id_map[raw_id] = next_serial_id
                next_serial_id += 1
            display_id = id_map[raw_id]

            l, t, r_b, b_b = map(int, track.to_ltrb())
            face_crop = frame[max(0, t):min(600, b_b), max(0, l):min(800, r_b)]
            
            if face_crop.size == 0: continue
            rgb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)
            mp_results = face_mesh.process(rgb)

            if mp_results.multi_face_landmarks:
                landmarks = mp_results.multi_face_landmarks[0]
                fh, fw, _ = face_crop.shape
                ear = (eye_ratio(landmarks.landmark, LEFT_EYE, fw, fh) + eye_ratio(landmarks.landmark, RIGHT_EYE, fw, fh)) / 2
                m_ratio = mouth_ratio(landmarks.landmark, fw, fh)
                
                # ML logic
                if ml_model:
                    pred = ml_model.predict([[ear, m_ratio, landmarks.landmark[1].x]])[0]
                else:
                    pred = 1 if ear > 0.22 else 0
                
                status = "Attentive" if pred == 1 else "Not Attentive"
                color = (0, 255, 0) if pred == 1 else (0, 0, 255)

                entry = {"student_id": int(display_id), "time": time.strftime("%H:%M:%S"), "status": status, "attention": int(pred)}
                current_data[display_id] = entry

                if time.time() - last_save_time > 1.0: # Throttled Save
                    save_to_csv(entry, mode)
                    last_save_time = time.time()

                cv2.rectangle(frame, (l, t), (r_b, b_b), color, 2)
                cv2.putText(frame, f"Student {display_id}: {status}", (l, t-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        # UI Overlay
        cv2.rectangle(frame, (10, 10), (230, 50), (0, 0, 0), -1)
        cv2.putText(frame, f"Students In Class: {active_count}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        _, buffer = cv2.imencode('.jpg', frame)
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

    cap.release()

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/upload_video", methods=["POST"])
def upload_video():
    global video_source; file = request.files["file"]; path = "uploaded_video.mp4"
    file.save(path); video_source = path
    return {"message": "uploaded"}

@app.route("/start_live", methods=["POST"])
def start_live():
    global video_source; video_source = 0
    return {"message": "live started"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)