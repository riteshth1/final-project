import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'database', 'vote.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # AI Model Thresholds
    ARCFACE_THRESHOLD = 0.6
    LIVENESS_THRESHOLD = 0.8
    
    # Paths
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'static', 'uploads')
