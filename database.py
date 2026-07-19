from datetime import datetime
import sqlite3
import numpy as np

class AttendanceDatabase:
    def __init__(self):
        self.db_path = "system_matrix.db"
        self.init_db()

    def init_db(self):
        """Creates local relational schemas supporting high-dimensional vector blobs."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Schema 1: Core personnel register storing 512-D float vectors as raw binary BLOBs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                face_vector BLOB NOT NULL
            )
        """)

        # Schema 2: Relational transaction log mapping to the personnel table via the user's name
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
        conn.close()
        print("[AURA // DB] Relational vector engine structures validated.")

    def register_user(self, name, embedding):
        """
        Serializes and saves a 512-D neural network embedding directly into storage.
        Expects a NumPy array from the modern AI Engine.
        """
        if embedding is None:
            return False, "AI engine failed to provide a valid face vector embedding."

        # Convert the float array into compact, raw binary data for SQLite storage
        binary_blob = embedding.astype(np.float32).tobytes()

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (name, face_vector) VALUES (?, ?)",
                (name, binary_blob),
            )
            conn.commit()
            conn.close()
            return True, f"Successfully registered {name} in Vector Database."
        except sqlite3.IntegrityError:
            conn.close()
            return False, f"User '{name}' already exists in the system."

    def fetch_all_vectors(self):
        """Retrieves all registered personnel and unpacks their raw binary embeddings."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, face_vector FROM users")
        rows = cursor.fetchall()
        conn.close()

        records = []
        for user_id, name, blob_data in rows:
            # Reconstruct the numpy 512-D array instantly from the binary stream
            embedding = np.frombuffer(blob_data, dtype=np.float32)
            records.append({
                "id": user_id,
                "name": name,
                "embedding": embedding
            })
        return records

    def log_attendance(self, name):
        """Relates current timestamp to target user row inside the ledger and exports to CSV."""
        import csv
        import os

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE name = ?", (name,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return False

        user_id = row[0]
        now = datetime.now()
        today_date = now.strftime("%Y-%m-%d")
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

        # Anti-Duplication Check: Prevent multiple punch-ins within the same calendar day
        cursor.execute("""
            SELECT id FROM attendance 
            WHERE user_id = ? AND timestamp LIKE ?
        """, (user_id, f"{today_date}%"))

        if cursor.fetchone():
            conn.close()
            return False  # Already registered today

        # 1. Insert into Relational SQLite Database
        cursor.execute(
            "INSERT INTO attendance (user_id, timestamp, status) VALUES (?, ?, ?)",
            (user_id, timestamp, "Present"),
        )
        conn.commit()
        conn.close()

        # 2. Live Export Stream straight to a CSV file
        csv_file = "attendance_ledger.csv"
        file_exists = os.path.isfile(csv_file)

        try:
            with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    # Create headers if file is fresh
                    writer.writerow(["Timestamp", "User ID", "Personnel Name", "Status"])
                writer.writerow([timestamp, user_id, name, "Present"])
            print(f"[AURA // DB] Relational log successfully flushed to {csv_file}")
        except Exception as e:
            print(f"[AURA // DB] CSV Write Error: {e}")

        return True