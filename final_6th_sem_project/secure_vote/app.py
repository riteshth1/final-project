from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from .config import Config
import os

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.biometric_login'

    @app.route('/')
    def landing():
        return render_template('landing.html')

    @login_manager.user_loader
    def load_user(user_id):
        from .models.user import User
        return User.query.get(int(user_id))

    # Ensure necessary directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.root_path, 'database'), exist_ok=True)

    # Register Blueprints
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.voting import voting_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(voting_bp)

    with app.app_context():
        # Import models here to ensure they are registered with SQLAlchemy
        from .models.user import User
        from .models.election import Election
        from .models.candidate import Candidate
        from .models.vote import Vote
        db.create_all()

    @app.cli.command("seed-db")
    def seed_db():
        from .models.user import User
        from .models.election import Election
        from .models.candidate import Candidate
        from datetime import datetime, timedelta

        # Create Admin
        if not User.query.filter_by(voter_id="ADMIN-001").first():
            admin = User(voter_id="ADMIN-001", full_name="System Admin", is_admin=True, is_verified=True)
            db.session.add(admin)

        # Create Election
        if not Election.query.first():
            election = Election(
                title="2026 District 9 General Election",
                description="General election for the District 9 representative.",
                end_time=datetime.utcnow() + timedelta(days=30)
            )
            db.session.add(election)
            db.session.commit()

            # Add Candidates
            candidates = [
                ("Sarah Jenkins", "Progressive Alliance", "Advocating for sustainable urban transformation.", "Incumbent"),
                ("Marcus Thorne", "Conservative Union", "Focused on economic revitalization.", "Challenger"),
                ("Elena Rodriguez", "Unity Party", "Championing healthcare accessibility.", "Independent")
            ]
            for name, party, bio, ctype in candidates:
                db.session.add(Candidate(election_id=election.id, name=name, party=party, biography=bio, candidate_type=ctype))
            
            db.session.commit()
            print("Database seeded successfully!")

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
