import cv2
import numpy as np
from insightface.app import FaceAnalysis

class AuraAIEngine:
    def __init__(self):
        print("[AURA // AI] Initializing Deep Learning Graph (ArcFace + RetinaFace)...")
        
        # Explicit execution fallback mapping for your system configuration
        self.app = FaceAnalysis(
            name='buffalo_l', 
            providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
        )
        
        # ctx_id=0 binds execution paths to your NVIDIA card if drivers match, fallback is handled automatically
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        print("[AURA // AI] Neural Network successfully mapped to target hardware architectures.")

    def extract_face_embeddings(self, frame):
        """
        Analyzes a raw, live BGR video frame.
        Returns a list of tuples containing: (bbox, embedding)
        """
        if frame is None or frame.size == 0:
            return []

        # Pass image matrix down the neural net graph
        faces = self.app.get(frame)
        
        extracted_faces = []
        for face in faces:
            # Cast coordinates cleanly to integer arrays for OpenCV bounding boxes
            bbox = face.bbox.astype(int)
            # Pull the 512-dimensional floating-point mathematical identity signature vector
            embedding = face.embedding
            
            extracted_faces.append((bbox, embedding))
            
        return extracted_faces

    @staticmethod
    def compute_similarity(embedding_1, embedding_2):
        """
        Calculates the exact Cosine Similarity between two 512-D space vectors.
        Returns a value between -1.0 and 1.0 (Higher means identical profiles).
        """
        dot_product = np.dot(embedding_1, embedding_2)
        norm_1 = np.linalg.norm(embedding_1)
        norm_2 = np.linalg.norm(embedding_2)
        
        if norm_1 == 0 or norm_2 == 0:
            return 0.0
            
        cosine_score = dot_product / (norm_1 * norm_2)
        return float(cosine_score)