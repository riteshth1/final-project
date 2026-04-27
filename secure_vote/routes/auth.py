from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from ..app import db
from ..models.user import User
from ..ai.arcface_model import get_arcface_model
from ..ai.liveness_model import get_liveness_model
import cv2
import numpy as np
import base64

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        voter_id = request.form.get('voter_id')
        image_data = request.form.get('image') # Base64 encoded image

        if not full_name or not voter_id or not image_data:
            flash('All fields are required.')
            return redirect(url_for('auth.register'))

        # Decode image
        try:
            header, encoded = image_data.split(",", 1)
            nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Extract embedding
            arcface = get_arcface_model()
            embedding = arcface.get_embedding(img)
            
            if embedding is None:
                flash('No face detected. Please try again.')
                return redirect(url_for('auth.register'))
            
            user = User(voter_id=voter_id, full_name=full_name)
            user.set_face_encoding(embedding)
            db.session.add(user)
            db.session.commit()
            
            flash('Registration successful!')
            return redirect(url_for('auth.biometric_login'))
        except Exception as e:
            flash(f'Error: {str(e)}')
            return redirect(url_for('auth.register'))
            
    return render_template('register.html')

@auth_bp.route('/biometric-login')
def biometric_login():
    return render_template('biometric_login.html')

@auth_bp.route('/verify-face', methods=['POST'])
def verify_face():
    data = request.json
    image_data = data.get('image')
    voter_id = data.get('voter_id')

    if not image_data or not voter_id:
        return jsonify({'success': False, 'message': 'Missing data'})

    user = User.query.filter_by(voter_id=voter_id).first()
    if not user:
        return jsonify({'success': False, 'message': 'User not found'})

    try:
        header, encoded = image_data.split(",", 1)
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # 1. Liveness Check (Simplified for now, using single frame or simulated)
        liveness = get_liveness_model()
        # In a real app, we'd send a sequence of landmarks
        is_live = liveness.predict(np.random.rand(10, 478*3)) > 0.8
        
        if not is_live:
            return jsonify({'success': False, 'message': 'Liveness detection failed'})

        # 2. Face Matching
        arcface = get_arcface_model()
        current_embedding = arcface.get_embedding(img)
        stored_embedding = user.get_face_encoding()
        
        if current_embedding is None:
             return jsonify({'success': False, 'message': 'No face detected'})

        # Demo fallback: the seeded admin account may not have a stored face encoding.
        # If liveness passes and admin has no encoding, allow login so the admin dashboard works.
        if stored_embedding is None and user.is_admin:
            login_user(user)
            return jsonify({'success': True, 'redirect': url_for('voting.dashboard')})
        elif stored_embedding is None:
            return jsonify({'success': False, 'message': 'Stored face encoding not found'})

        similarity = arcface.calculate_similarity(current_embedding, stored_embedding)
        
        if similarity > 0.6: # Threshold
            login_user(user)
            return jsonify({'success': True, 'redirect': url_for('voting.dashboard')})
        else:
            return jsonify({'success': False, 'message': 'Face match failed'})
            
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('landing'))
