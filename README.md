# AURA // AI-Powered Facial Attendance & Anti-Spoofing System

A decoupled, real-time biometric attendance system built with **FastAPI**, **InsightFace** (`buffalo_l` + built-in RGB liveness anti-spoofing), **SQLite**, and **CustomTkinter**.

## Features

- **Real-Time Facial Recognition**: Uses InsightFace ArcFace 512-D embeddings with cosine similarity matching (`MATCH_THRESHOLD = 0.45`).
- **RGB Liveness Anti-Spoofing**: Integrates InsightFace's native `liveness` addon to detect and block photo/screen spoof attempts during both registration and verification.
- **Decoupled Client-Server Architecture**: Runs the AI inference and database layer in a FastAPI backend (`server.py`) separate from the desktop camera terminal (`app.py`).
- **Voice Feedback**: Asynchronous text-to-speech alerts (`voice.py`) using `gTTS` and `sounddevice` for authentication, registration, and spoof warnings.
- **Live Transaction Logstream**: Real-time attendance log viewer synced from SQLite (`system_matrix.db`).
- **Admin Management Panel**: Separate interface (`admin_app.py`) to view, update, or remove registered users.

## Project Structure

```text
AI_Attendance/
├── server.py          # FastAPI backend (registration, verification, logs API)
├── ai_engine.py       # InsightFace recognition + RGB liveness wrapper
├── database.py        # SQLite database handler for users and attendance logs
├── app.py             # CustomTkinter biometric camera terminal client
├── admin_app.py       # Admin panel for user management
├── detector.py        # Face detection/alignment helper
├── voice.py           # Asynchronous TTS voice feedback module
├── requirements.txt   # Core project dependencies
├── .gitignore         # Excludes venvs, local DB, caches, and generated files
└── README.md          # Project documentation
```

## Prerequisites

- **Python 3.12** (recommended for prebuilt `onnxruntime` and `opencv-python` wheels)
- Webcam / V4L2-compatible camera (Linux)
- Optional: NVIDIA GPU with CUDA support (falls back to CPU automatically)

On Fedora Linux, install Python 3.12 and Tkinter headers if needed:

```bash
sudo dnf install python3.12 python3.12-devel python3.12-tkinter
```

## Installation

1. Clone the repository:

```bash
git clone git@github.com:YOUR_USERNAME/AI_Attendance.git
cd AI_Attendance
```

2. Create and activate a Python 3.12 virtual environment:

```bash
python3.12 -m venv Attend_venv
source Attend_venv/bin/activate
```

3. Install dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## Usage

Open separate terminal windows, activate the virtual environment (`source Attend_venv/bin/activate`) in each, and start the services in order:

1. **Start the AI Backend Server**

```bash
python server.py
```

On first run, InsightFace will automatically download the `buffalo_l` model pack and the `liveness.onnx` anti-spoofing addon.

2. **Start the Camera Terminal**

```bash
python app.py
```

3. **Start the Admin Panel (Optional)**

```bash
python admin_app.py
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/register` | Registers a new user's 512-D face vector (blocks spoofs with HTTP `403`). |
| `POST` | `/api/v1/verify` | Verifies a live frame and returns `authenticated`, `unrecognized`, or `spoof_detected`. |
| `GET` | `/api/v1/logs` | Returns the 10 most recent verified attendance check-ins. |

## Notes

- **Liveness Threshold**: In `ai_engine.py`, `liveness_threshold` defaults to `0.8`. Lower it slightly (e.g., `0.65`–`0.75`) in harsh lighting or raise it for stricter anti-spoofing.
- **Database**: `system_matrix.db` is created locally at runtime and excluded from Git via `.gitignore`.