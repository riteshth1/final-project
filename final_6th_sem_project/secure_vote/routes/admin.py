from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from ..app import db
from ..models.election import Election
from ..models.candidate import Candidate
from ..models.user import User
from ..models.vote import Vote
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin')
@login_required
def dashboard():
    if not current_user.is_admin:
        return redirect(url_for('voting.dashboard'))
    
    # Fetch stats
    total_votes = Vote.query.count()
    online_voters = User.query.filter_by(is_verified=True).count() # Simplified
    
    return render_template('admin_dashboard.html', total_votes=total_votes, online_voters=online_voters)

@admin_bp.route('/admin/stats')
@login_required
def get_stats():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    total_votes = Vote.query.count()
    # Mock participation over time
    participation = [
        {'time': '08:00', 'votes': 1200},
        {'time': '12:00', 'votes': 4500},
        {'time': '16:00', 'votes': 8200},
        {'time': 'NOW', 'votes': total_votes}
    ]
    
    return jsonify({
        'total_votes': total_votes,
        'participation': participation,
        'security_incidents': 0
    })

@admin_bp.route('/admin/live-stream')
@login_required
def live_stream():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    recent_votes = Vote.query.order_by(Vote.timestamp.desc()).limit(10).all()
    stream_data = []
    for v in recent_votes:
        stream_data.append({
            'timestamp': v.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'voter_id': v.voter.voter_id,
            'method': 'ArcFace + LSTM',
            'result': 'Success',
            'checksum': v.checksum[:10] + '...'
        })
    return jsonify(stream_data)

@admin_bp.route('/admin/create-election', methods=['POST'])
@login_required
def create_election():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.form
    new_election = Election(
        title=data.get('title'),
        description=data.get('description'),
        end_time=datetime.strptime(data.get('end_time'), '%Y-%m-%dT%H:%M')
    )
    db.session.add(new_election)
    db.session.commit()
    return redirect(url_for('admin.dashboard'))
