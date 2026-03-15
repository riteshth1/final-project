import cv2
import mediapipe as mp
import numpy as np

class LandmarkExtractor:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5
        )

    def extract_landmarks(self, image):
        """
        Extracts 478 face landmarks from an image.
        """
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(image_rgb)
        
        if not results.multi_face_landmarks:
            return None
            
        landmarks = []
        for face_landmarks in results.multi_face_landmarks:
            for lm in face_landmarks.landmark:
                landmarks.append([lm.x, lm.y, lm.z])
        
        return np.array(landmarks)

# Singleton instance
landmark_extractor = None

def get_landmark_extractor():
    global landmark_extractor
    if landmark_extractor is None:
        landmark_extractor = LandmarkExtractor()
    return landmark_extractor
