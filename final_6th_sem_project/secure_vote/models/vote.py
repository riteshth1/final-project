from ..app import db
from datetime import datetime
import hashlib

class Vote(db.Model):
    __tablename__ = 'votes'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    election_id = db.Column(db.Integer, db.ForeignKey('elections.id'), nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    checksum = db.Column(db.String(64), nullable=False) # SHA-256 hash

    def generate_checksum(self):
        data = f"{self.user_id}{self.election_id}{self.candidate_id}{self.timestamp}"
        return hashlib.sha256(data.encode()).hexdigest()

    def __repr__(self):
        return f'<Vote {self.id} by User {self.user_id}>'
