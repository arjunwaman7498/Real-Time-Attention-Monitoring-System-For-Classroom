import cv2
import mediapipe as mp
import numpy as np
import csv

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

MOUTH_TOP = 13
MOUTH_BOTTOM = 14
MOUTH_LEFT = 78
MOUTH_RIGHT = 308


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


def collect_data():
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

    cap = cv2.VideoCapture(0)

    file = open("training_data.csv", mode='a', newline='')
    writer = csv.writer(file)

    print("Press A for Attentive, N for Not Attentive, Q to quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (800, 600))
        h, w, _ = frame.shape

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb)

        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:

                ear = (eye_ratio(face_landmarks.landmark, LEFT_EYE, w, h) +
                       eye_ratio(face_landmarks.landmark, RIGHT_EYE, w, h)) / 2

                m_ratio = mouth_ratio(face_landmarks.landmark, w, h)

                nose_x = face_landmarks.landmark[1].x

                cv2.putText(frame, f"EAR: {round(ear,2)}", (30, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

                cv2.putText(frame, f"Mouth: {round(m_ratio,2)}", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

                key = cv2.waitKey(1)

                if key == ord('a'):
                    writer.writerow([ear, m_ratio, nose_x, 1])
                    print("Saved: Attentive")

                elif key == ord('n'):
                    writer.writerow([ear, m_ratio, nose_x, 0])
                    print("Saved: Not Attentive")

        cv2.imshow("Data Collection", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    file.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    collect_data()