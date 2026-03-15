from ..app import db

class Candidate(db.Model):
    __tablename__ = 'candidates'
    id = db.Column(db.Integer, primary_key=True)
    election_id = db.Column(db.Integer, db.ForeignKey('elections.id'), nullable=False)
    name = db.Column(db.String(128), nullable=False)
    party = db.Column(db.String(128), nullable=True)
    biography = db.Column(db.Text, nullable=True)
    candidate_type = db.Column(db.String(64), nullable=True) # e.g., 'Incumbent', 'Challenger'
    photo_url = db.Column(db.String(256), nullable=True)

    votes = db.relationship('Vote', backref='candidate', lazy='dynamic')

    def __repr__(self):
        return f'<Candidate {self.name}>'
