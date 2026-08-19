# Real-Time Classroom Attention Monitoring System

An AI-powered classroom monitoring system that analyzes student attention levels in real time using computer vision and machine learning techniques. The system detects students, estimates gaze direction, tracks head movements, and visualizes classroom engagement through an interactive dashboard.

---

## Features

- Real-time attention detection
- Recorded video analysis
- Dashboard visualization
- Student attention analytics
- Machine learning-based attention prediction

---

## Technologies Used

### Backend

- Python
- Flask
- OpenCV
- YOLOv8
- MediaPipe
- Machine Learning

### Frontend

- React.js
- Vite
- JavaScript
- CSS

### Dashboard

- React.js
- Real-time Analytics
- Data Visualization

---

## Project Structure

```text
AMTS-main/
│
├── backend/
├── dashboard/
├── frontend/
└── README.md
```

---

## System Workflow

```text
Video Input
        ↓
Student Detection (YOLOv8)
        ↓
Face Landmark Detection (MediaPipe)
        ↓
Gaze Estimation
        ↓
Head Pose Tracking
        ↓
Attention Analysis
        ↓
Dashboard Visualization
```

---

## Installation

### Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Install Frontend Dependencies

```bash
cd frontend
npm install
```

### Run the Backend Server

```bash
cd backend
python app.py
```

### Run the Frontend Application

```bash
cd frontend
npm run dev
```

### Run the Dashboard

```bash
cd dashboard
python app.py
```

---

## Results

- Real-time classroom engagement analysis
- Face detection and tracking
- Gaze estimation and head pose tracking
- Interactive dashboard for attention visualization
- Achieved more than 90% detection accuracy during testing

---

## Future Improvements

- Emotion detection
- Multi-camera classroom monitoring
- Attendance integration
- Cloud deployment
- Advanced instructor analytics

---

## Author

**Arjun Waman**
BE(Information Technology)

---

## License

This project is intended for educational and research purposes.
