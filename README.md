# AI-Powered Attendance & Security System

A fast, modern facial recognition attendance system designed for exhibitions. It uses an AI backend to scan faces, a sleek camera interface for guests to check in, and a separate management panel for administrators.

---

## 🛠️ System Overview

The project is split into three simple programs that run at the same time:

1. **`server.py` (The Brain)**: Runs the background AI processing, analyzes facial fingerprints, and handles the database storage.
2. **`app.py` (The Camera Terminal)**: The main screen that guests see. It displays the live camera view, logs attendance, and automatically creates a digital ID access badge when a new person registers.
3. **`admin_app.py` (The Admin Control)**: A private panel for you to see all registered people, change someone's name, or delete someone to revoke their access instantly.

---

## 📂 Project Directory Structure

```text
AI_Attendance/
├── .gitignore         # Keeps local databases and temp badges off GitHub
├── README.md          # This instruction sheet
├── requirements.txt   # The list of Python libraries needed to run the app
├── server.py          # Backend AI server
├── app.py             # Main frontend camera screen
└── admin_app.py       # Admin management screen
