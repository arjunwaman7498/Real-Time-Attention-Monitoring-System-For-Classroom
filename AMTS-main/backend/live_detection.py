import cv2
import mediapipe as mp
import numpy as np
import joblib
import csv
import os
from datetime import datetime
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

# Load models
yolo = YOLO("yolov8n.pt")
model = joblib.load("attention_model.pkl")
tracker = DeepSort(max_age=30)

# Landmark indices
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

MOUTH_TOP = 13
MOUTH_BOTTOM = 14
MOUTH_LEFT = 78
MOUTH_RIGHT = 308

# Screenshot control (avoid spam)
last_capture_time = {}

def eye_ratio(landmarks, indices, w, h):
    pts = [(int(landmarks[i].x*w), int(landmarks[i].y*h)) for i in indices]
    v1 = np.linalg.norm(np.array(pts[1]) - np.array(pts[5]))
    v2 = np.linalg.norm(np.array(pts[2]) - np.array(pts[4]))
    h1 = np.linalg.norm(np.array(pts[0]) - np.array(pts[3]))
    return (v1 + v2) / (2*h1)

def mouth_ratio(landmarks, w, h):
    top = np.array([landmarks[MOUTH_TOP].x*w, landmarks[MOUTH_TOP].y*h])
    bottom = np.array([landmarks[MOUTH_BOTTOM].x*w, landmarks[MOUTH_BOTTOM].y*h])
    left = np.array([landmarks[MOUTH_LEFT].x*w, landmarks[MOUTH_LEFT].y*h])
    right = np.array([landmarks[MOUTH_RIGHT].x*w, landmarks[MOUTH_RIGHT].y*h])
    return np.linalg.norm(top-bottom) / np.linalg.norm(left-right)

def run_system():
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

    cap = cv2.VideoCapture(0)

    # Create CSV file
    with open("live_data.csv", mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["student_id", "time", "status", "score"])

    print("System Running... Press 'q' to stop")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (800, 600))

        results = yolo(frame)
        detections = []

        for r in results:
            boxes = r.boxes.xyxy.cpu().numpy()

            for box in boxes:
                x1, y1, x2, y2 = map(int, box)
                w_box = x2 - x1
                h_box = y2 - y1

                detections.append(([x1, y1, w_box, h_box], 1.0, 'face'))

        tracks = tracker.update_tracks(detections, frame=frame)

        for track in tracks:
            if not track.is_confirmed():
                continue

            track_id = track.track_id
            l, t, w_box, h_box = map(int, track.to_ltrb())

            face_crop = frame[t:t+h_box, l:l+w_box]
            if face_crop.size == 0:
                continue

            rgb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)
            mp_results = face_mesh.process(rgb)

            if mp_results.multi_face_landmarks:
                for face_landmarks in mp_results.multi_face_landmarks:

                    fh, fw, _ = face_crop.shape

                    ear = (eye_ratio(face_landmarks.landmark, LEFT_EYE, fw, fh) +
                           eye_ratio(face_landmarks.landmark, RIGHT_EYE, fw, fh)) / 2

                    m_ratio = mouth_ratio(face_landmarks.landmark, fw, fh)
                    nose_x = face_landmarks.landmark[1].x

                    # ML prediction
                    pred = model.predict([[ear, m_ratio, nose_x]])[0]

                    # Convert to score
                    score = 1 if pred == 1 else 0

                    if pred == 1:
                        status = "Attentive"
                        color = (0,255,0)
                    else:
                        status = "Not Attentive"
                        color = (0,0,255)

                    # Save to CSV
                    current_time = datetime.now().strftime("%H:%M:%S")

                    with open("live_data.csv", mode='a', newline='') as file:
                        writer = csv.writer(file)
                        writer.writerow([track_id, current_time, status, score])

                    # ALERT SYSTEM
                    if status == "Not Attentive":
                        cv2.putText(frame, "⚠ ALERT!", (l, t-35),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)

                    # SCREENSHOT (with delay control)
                    if status == "Not Attentive":
                        if track_id not in last_capture_time:
                            last_capture_time[track_id] = 0

                        if datetime.now().timestamp() - last_capture_time[track_id] > 5:
                            if not os.path.exists("screenshots"):
                                os.makedirs("screenshots")

                            filename = f"screenshots/student_{track_id}_{int(datetime.now().timestamp())}.jpg"
                            cv2.imwrite(filename, frame)

                            last_capture_time[track_id] = datetime.now().timestamp()

                    # Draw bounding box
                    cv2.rectangle(frame, (l,t), (l+w_box,t+h_box), color, 2)

                    # Label
                    cv2.putText(frame, f"ID {track_id}: {status}",
                                (l, t-10),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6, color, 2)

        cv2.imshow("Final AI Attention System", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_system()