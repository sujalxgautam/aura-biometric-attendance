import cv2
import numpy as np


class FaceProcessor:

    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            "models/haarcascade_frontalface_default.xml"
        )
        self.eye_cascade = cv2.CascadeClassifier("models/haarcascade_eye.xml")

        # Blink Tracking State Machine variables
        self.blink_counter = 0
        self.eye_closed_frames = 0
        self.is_liveness_verified = False

    def align_and_crop(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if self.face_cascade.empty():
            return None, None

        # 1. Detect primary face area
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
        )

        if len(faces) == 0:
            return None, None

        (x, y, w, h) = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)[0]
        face_roi_gray = gray[y : y + h, x : x + w]

        # 2. Scan for eyes within the isolated facial zone
        # We lower minNeighbors slightly to make eye tracking more flexible
        eyes = self.eye_cascade.detectMultiScale(
            face_roi_gray, scaleFactor=1.1, minNeighbors=5, minSize=(15, 15)
        )

        angle = 0
        left_eye_center = (x + int(w * 0.3), y + int(h * 0.4))
        right_eye_center = (x + int(w * 0.7), y + int(h * 0.4))

        # ELEGANT BLINK ENGINE:
        # If a face is found but the eye classifier finds fewer than 2 eyes,
        # it strongly implies that the eyelids are closed or blinking.
        eyes_closed = len(eyes) < 2

        if len(eyes) >= 2:
            eyes = sorted(eyes, key=lambda e: e[0])
            ex1, ey1, ew1, eh1 = eyes[0]
            ex2, ey2, ew2, eh2 = eyes[1]

            left_eye_center = (x + ex1 + int(ew1 / 2), y + ey1 + int(eh1 / 2))
            right_eye_center = (x + ex2 + int(ew2 / 2), y + ey2 + int(eh2 / 2))

            # Compute tilt correction metrics
            d_y = right_eye_center[1] - left_eye_center[1]
            d_x = right_eye_center[0] - left_eye_center[0]
            angle = np.degrees(np.arctan2(d_y, d_x))

        # 3. State Machine Processing
        if eyes_closed:
            self.eye_closed_frames += 1
        else:
            # A normal human blink takes roughly 100ms to 400ms.
            # At 30 FPS, that spans between 2 to 10 video frames.
            if 2 <= self.eye_closed_frames <= 10:
                self.blink_counter += 1
                if self.blink_counter >= 1:
                    self.is_liveness_verified = True
            self.eye_closed_frames = 0

        # 4. Geometry Normalization and Image Crop Output
        pivot = (int(x + w / 2), int(y + h / 2))
        rot_mat = cv2.getRotationMatrix2D(pivot, angle, 1.0)

        h_f, w_f, _ = frame.shape
        rotated_frame = cv2.warpAffine(frame, rot_mat, (w_f, h_f))

        pad_x, pad_y = int(w * 0.1), int(h * 0.1)
        crop_xmin = max(0, x - pad_x)
        crop_ymin = max(0, y - pad_y)
        crop_xmax = min(w_f, x + w + pad_x)
        crop_ymax = min(h_f, y + h + pad_y)

        cropped_face = rotated_frame[crop_ymin:crop_ymax, crop_xmin:crop_xmax]

        metadata = {
            "bbox": (x, y, w, h),
            "left_eye": left_eye_center,
            "right_eye": right_eye_center,
            "blinks": self.blink_counter,
            "verified": self.is_liveness_verified,
            "eyes_found": len(eyes),
        }

        return cropped_face, metadata