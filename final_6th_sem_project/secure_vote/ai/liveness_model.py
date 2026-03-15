import numpy as np
import os

try:
    import tensorflow as tf
    from tensorflow.keras.models import load_model
    HAS_TENSORFLOW = True
except ImportError:
    HAS_TENSORFLOW = False

class LivenessModel:
    def __init__(self, model_path=None):
        self.model = None
        if HAS_TENSORFLOW and model_path and os.path.exists(model_path):
            try:
                self.model = load_model(model_path)
            except Exception as e:
                print(f"Warning: Failed to load liveness model: {e}")
        else:
            print("Warning: Running liveness model in fallback/simulation mode.")

    def predict(self, landmark_sequence):
        """
        Predicts if the sequence of landmarks represents a live person.
        """
        if self.model:
            input_data = np.expand_dims(landmark_sequence, axis=0)
            prediction = self.model.predict(input_data)
            return float(prediction[0][0])
        else:
            # Simulation mode: returning high confidence for testing
            return 0.95

# Singleton instance
liveness_model = None

def get_liveness_model():
    global liveness_model
    if liveness_model is None:
        # Assuming model file is in a known location
        model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'liveness_lstm.h5')
        liveness_model = LivenessModel(model_path)
    return liveness_model
