import base64
import os
import sys
import threading
import requests

# Wayland display environment forcing layer
os.environ["QT_QPA_PLATFORM"] = "xcb"

import cv2
import customtkinter as ctk
from detector import FaceProcessor
from PIL import Image, ImageTk
from voice import VoiceOutput

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class PremiumClientTerminal(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("AURA // Biometric Edge Terminal")
        self.geometry("1120x660")
        self.resizable(False, False)
        self.configure(fg_color="#0F1015")

        self.processor = FaceProcessor()
        self.server_url = "http://127.0.0.1:8000"

        # Rate-limiting tracking variable for welcome messages
        self.last_spoken_user = None
        
        # Asynchronous non-blocking network control execution flags
        self.is_processing = False
        self.identity_text = "IDENTITY // ACCESS LOCKED"

        # Activate the standalone voice component
        try:
            self.voice = VoiceOutput()
            self.voice_active = True
        except Exception:
            self.voice_active = False

        self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ------------------ LEFT VIEWPORT PANEL ------------------
        self.left_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.left_frame.grid(row=0, column=0, padx=30, pady=20, sticky="nsew")

        self.brand_label = ctk.CTkLabel(
            self.left_frame,
            text="SYSTEM TERMINAL // LIVE STREAM ANALYSIS",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            text_color="#565D6D",
        )
        self.brand_label.pack(anchor="w", pady=(10, 15))

        self.video_label = ctk.CTkLabel(self.left_frame, text="")
        self.video_label.pack(fill="both", expand=True)

        # ------------------ RIGHT CONTROL CONSOLE ------------------
        self.right_frame = ctk.CTkFrame(
            self, fg_color="#16171E", corner_radius=16, width=320
        )
        self.right_frame.grid(
            row=0, column=1, padx=(10, 30), pady=35, sticky="nsew"
        )
        self.right_frame.grid_propagate(False)

        self.header_container = ctk.CTkFrame(
            self.right_frame, fg_color="transparent"
        )
        self.header_container.pack(fill="x", padx=25, pady=(25, 5))

        self.enroll_label = ctk.CTkLabel(
            self.header_container,
            text="Identity Registration",
            font=ctk.CTkFont(family="Inter", size=16, weight="bold"),
            text_color="#FFFFFF",
        )
        self.enroll_label.pack(side="left")

        self.net_status_badge = ctk.CTkLabel(
            self.header_container,
            text="● ONLINE",
            font=ctk.CTkFont(family="Inter", size=9, weight="bold"),
            text_color="#8BC34A",
        )
        self.net_status_badge.pack(side="right", pady=(4, 0))

        self.enroll_sub = ctk.CTkLabel(
            self.right_frame,
            text="Commit raw facial vectors to the secure system matrix.",
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#7E8494",
            wraplength=260,
            justify="left",
        )
        self.enroll_sub.pack(anchor="w", padx=25, pady=(0, 15))

        self.name_entry = ctk.CTkEntry(
            self.right_frame,
            placeholder_text="Enter unique user alias",
            width=270,
            height=40,
            fg_color="#1E202B",
            border_color="#262938",
            border_width=1,
            corner_radius=8,
            text_color="#FFFFFF",
            placeholder_text_color="#565D6D",
            font=ctk.CTkFont(family="Inter", size=12),
        )
        self.name_entry.pack(padx=25, pady=5)

        self.enroll_btn = ctk.CTkButton(
            self.right_frame,
            text="Sync Vector Signature",
            fg_color="#FFFFFF",
            hover_color="#E4E6EB",
            text_color="#0F1015",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            height=40,
            width=270,
            corner_radius=8,
            command=self.enroll_profile,
        )
        self.enroll_btn.pack(padx=25, pady=12)

        self.divider = ctk.CTkFrame(
            self.right_frame, height=1, fg_color="#262938", width=270
        )
        self.divider.pack(pady=15)

        self.status_title = ctk.CTkLabel(
            self.right_frame,
            text="TRANSACTION LOGSTREAM",
            font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
            text_color="#565D6D",
        )
        self.status_title.pack(anchor="w", padx=25, pady=(5, 5))

        self.log_textbox = ctk.CTkTextbox(
            self.right_frame,
            width=270,
            height=250,
            fg_color="#1E202B",
            border_color="#262938",
            border_width=1,
            corner_radius=8,
            font=ctk.CTkFont(family="Courier", size=11),
            text_color="#A3AED0",
        )
        self.log_textbox.pack(padx=25, pady=5)

        voice_msg = (
            "SYSTEM » Autonomous voice module active.\n"
            if self.voice_active
            else "SYSTEM » Audio module failed.\n"
        )
        self.log_textbox.insert(
            "0.0", f"SYSTEM » Initializing edge terminal...\n{voice_msg}"
        )
        self.log_textbox.configure(state="disabled")

        self.current_cropped_face = None

        # Kick off loops for video display frames and network database logs
        self.update_frame()
        self.update_logstream()
        self.protocol("WM_DELETE_WINDOW", self.cleanup)

    def log_to_ui(self, message):
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", f"BUS » {message}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def trigger_voice_feedback(self, phrase_text):
        """Streams voice audio asynchronously without bottlenecking frames."""
        if not self.voice_active:
            return

        def speech_worker(text):
            try:
                self.voice.speak(text)
            except Exception as e:
                print(f"[AUDIO ERROR] Playback issue: {e}")

        threading.Thread(
            target=speech_worker, args=(phrase_text,), daemon=True
        ).start()

    def cv_matrix_to_b64(self, matrix):
        """Encodes native color frames directly to base64 strings."""
        _, buffer = cv2.imencode(".jpg", matrix)
        return base64.b64encode(buffer).decode("utf-8")

    def enroll_profile(self):
        name = self.name_entry.get().strip()
        if not name:
            self.log_to_ui("ERR // Field completely empty.")
            return

        ret, current_frame = self.cap.read()
        if ret and current_frame is not None:
            current_frame = cv2.flip(current_frame, 1)
            b64_str = self.cv_matrix_to_b64(current_frame)

            try:
                payload = {"name": name, "frame_b64": b64_str}
                response = requests.post(
                    f"{self.server_url}/api/v1/register", json=payload
                )

                if response.status_code == 200:
                    self.log_to_ui(f"SYNC // Created record: {name}")
                    self.trigger_voice_feedback("Registration complete.")
                    self.name_entry.delete(0, "end")
                    self.processor.reset_liveness()
                else:
                    self.log_to_ui(f"ERR // {response.json().get('detail')}")
            except requests.exceptions.ConnectionError:
                self.log_to_ui("NET // API gateway server offline.")
        else:
            self.log_to_ui("ERR // Sensor frame empty.")

    def network_worker(self, frame_to_send):
        """Handles REST verification communication away from the main display loop thread."""
        try:
            b64_str = self.cv_matrix_to_b64(frame_to_send)
            payload = {"frame_b64": b64_str}
            response = requests.post(
                f"{self.server_url}/api/v1/verify", json=payload, timeout=0.5
            )

            if response.status_code == 200:
                self.net_status_badge.configure(text="● ONLINE", text_color="#8BC34A")
                res_data = response.json()
                identity = res_data.get("name", "Unknown")
                confidence = res_data.get("confidence", 0.0)

                if identity != "Unknown":
                    self.identity_text = f"USER MATCH // {identity.upper()} ({int(confidence * 100)}%)"

                    if res_data.get("logged_now"):
                        self.log_to_ui(f"PASS // Verified: {identity}")

                    if self.last_spoken_user != identity:
                        self.trigger_voice_feedback(f"Welcome, {identity}.")
                        self.last_spoken_user = identity
                else:
                    self.identity_text = "USER MATCH // PROFILE UNRESOLVED"
                    self.last_spoken_user = None
        except requests.exceptions.RequestException:
            self.identity_text = "NET // GATEWAY SERVER DROPPED"
            self.net_status_badge.configure(text="● OFFLINE", text_color="#5F5DE7")
        finally:
            # Drop processing lock to clear pipeline for the next thread instance
            self.is_processing = False

    def update_logstream(self):
        """Asynchronously polls the server log endpoint to update the log window."""
        def fetch_worker():
            try:
                response = requests.get(f"{self.server_url}/api/v1/logs", timeout=0.5)
                if response.status_code == 200:
                    logs = response.json().get("logs", [])
                    
                    self.log_textbox.configure(state="normal")
                    self.log_textbox.delete("1.0", "end")
                    
                    if not logs:
                        self.log_textbox.insert("end", "SYSTEM » Matrix empty.\nAwaiting verification...\n")
                    for log in logs:
                        self.log_textbox.insert("end", f"[{log['time']}] PUNCH » {log['name']}\n")
                        
                    self.log_textbox.configure(state="disabled")
            except requests.exceptions.ConnectionError:
                pass

        threading.Thread(target=fetch_worker, daemon=True).start()
        # Query database transactions automatically every 3 seconds
        self.after(3000, self.update_logstream)

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)

            # Keep the local processor active for registration snapshots
            try:
                cropped_face, meta = self.processor.align_and_crop(frame)
                self.current_cropped_face = cropped_face
            except Exception:
                meta = None

            # UNIVERSAL BYPASS FLUSH LAYER
            # Automatically ships the raw camera viewport frame directly to the server brain
            if not self.is_processing:
                self.is_processing = True
                frame_snapshot = frame.copy()
                
                def async_sender(img):
                    try:
                        b64_str = self.cv_matrix_to_b64(img)
                        payload = {"frame_b64": b64_str}
                        response = requests.post(
                            f"{self.server_url}/api/v1/verify", json=payload, timeout=0.8
                        )
                        if response.status_code == 200:
                            self.net_status_badge.configure(text="● ONLINE", text_color="#8BC34A")
                            res_data = response.json()
                            identity = res_data.get("name", "Unknown")
                            confidence = res_data.get("confidence", 0.0)

                            if identity != "Unknown":
                                self.identity_text = f"USER MATCH // {identity.upper()} ({int(confidence * 100)}%)"
                                if res_data.get("logged_now"):
                                    self.log_to_ui(f"PASS // Verified: {identity}")
                                if self.last_spoken_user != identity:
                                    self.trigger_voice_feedback(f"Welcome, {identity}.")
                                    self.last_spoken_user = identity
                            else:
                                self.identity_text = "IDENTITY // PROFILE UNRESOLVED"
                                self.last_spoken_user = None
                    except Exception:
                        self.identity_text = "NET // GATEWAY SERVER DROPPED"
                        self.net_status_badge.configure(text="● OFFLINE", text_color="#5F5DE7")
                    finally:
                        self.is_processing = False

                threading.Thread(target=async_sender, args=(frame_snapshot,), daemon=True).start()

            frame_resized = cv2.resize(frame, (710, 520))
            cv2_img = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(cv2_img)
            tk_img = ImageTk.PhotoImage(image=pil_img)

            self.video_label.configure(image=tk_img)
            self.video_label._image = tk_img

        self.after(33, self.update_frame)

    def cleanup(self):
        if self.cap.isOpened():
            self.cap.release()
        self.destroy()
        print("[INFO] Premium Client cleanly shut down.")


if __name__ == "__main__":
    app = PremiumClientTerminal()
    app.mainloop()