from ..app import db
from datetime import datetime
from flask_login import UserMixin
import json

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    voter_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(128), nullable=False)
    face_encoding = db.Column(db.Text, nullable=True)  # Stored as JSON string
    is_admin = db.Column(db.Boolean, default=False)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    votes = db.relationship('Vote', backref='voter', lazy='dynamic')

    def set_face_encoding(self, encoding_array):
        self.face_encoding = json.dumps(encoding_array.tolist() if hasattr(encoding_array, 'tolist') else encoding_array)

    def get_face_encoding(self):
        if self.face_encoding:
            return json.loads(self.face_encoding)
        return None

    def __repr__(self):
        return f'<User {self.voter_id}>'
