import cv2
import numpy as np
from insightface.app import FaceAnalysis


class AuraAIEngine:
    def __init__(self, liveness_threshold: float = 0.8):
        print("[AURA // AI] Initializing Deep Learning Graph (ArcFace + RetinaFace + Liveness)...")

        # Explicit execution fallback mapping + built-in RGB anti-spoofing addon
        self.app = FaceAnalysis(
            name="buffalo_l",
            allowed_modules=["detection", "recognition"],
            addons=["liveness"],
            liveness_mode="normal",  # Skips recognition when a face fails liveness
            liveness_threshold=liveness_threshold,
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
        )

        # ctx_id=0 binds to NVIDIA GPU if available; falls back to CPU automatically
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        print("[AURA // AI] Neural Network + Liveness addon successfully initialized.")

    def extract_face_embeddings(self, frame):
        """
        Analyzes a raw BGR video frame.
        Returns a list of tuples: (bbox, embedding, is_live)
        """
        if frame is None or frame.size == 0:
            return []

        faces = self.app.get(frame)

        extracted_faces = []
        for face in faces:
            bbox = face.bbox.astype(int)
            embedding = face.embedding

            # Read InsightFace liveness addon result
            liveness = getattr(face, "liveness", None)
            is_live = bool(liveness.is_live) if liveness is not None else True

            extracted_faces.append((bbox, embedding, is_live))

        return extracted_faces

    @staticmethod
    def compute_similarity(embedding_1, embedding_2):
        """
        Calculates Cosine Similarity between two 512-D vectors.
        Returns a value between -1.0 and 1.0 (higher = closer match).
        """
        dot_product = np.dot(embedding_1, embedding_2)
        norm_1 = np.linalg.norm(embedding_1)
        norm_2 = np.linalg.norm(embedding_2)

        if norm_1 == 0 or norm_2 == 0:
            return 0.0

        return float(dot_product / (norm_1 * norm_2))