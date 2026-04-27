from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from ..app import db
from ..models.election import Election
from ..models.candidate import Candidate
from ..models.user import User
from ..models.vote import Vote
from datetime import datetime
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__)

def _require_admin():
    if not current_user.is_admin:
        # Keep behavior consistent with existing code paths
        return False
    return True

def _get_current_election():
    """
    Returns an election to display in admin analytics.

    For submission robustness, we prefer an active election, but if the
    end_time has already passed we still return the active election so
    analytics/charts don't go blank.
    """
    election = (
        Election.query.filter_by(is_active=True)
        .order_by(Election.end_time.desc())
        .first()
    )
    if election:
        return election
    return Election.query.order_by(Election.created_at.desc()).first()

@admin_bp.route('/admin')
@login_required
def dashboard():
    if not _require_admin():
        return redirect(url_for('voting.dashboard'))
    
    election = _get_current_election()

    # Server-side quick stats; charts will still refresh from /admin/stats
    total_votes = Vote.query.filter_by(election_id=election.id).count() if election else 0

    online_voters = User.query.filter_by(is_verified=True).count()  # Simplified
    
    return render_template(
        'admin_dashboard.html',
        total_votes=total_votes,
        online_voters=online_voters,
        active_election_title=election.title if election else None
    )

@admin_bp.route('/admin/stats')
@login_required
def get_stats():
    if not _require_admin():
        return jsonify({'error': 'Unauthorized'}), 403

    online_voters = User.query.filter_by(is_verified=True).count()

    election = _get_current_election()
    if not election:
        return jsonify({
            'active_election_title': None,
            'total_votes': 0,
            'online_voters': online_voters,
            'candidate_votes': [],
            'participation': [],
            'security_incidents': 0
        })

    # Total votes for the active election
    total_votes = Vote.query.filter_by(election_id=election.id).count()

    # Votes per candidate (includes candidates with 0 votes via OUTER JOIN)
    candidate_votes_rows = (
        db.session.query(
            Candidate.id.label('candidate_id'),
            Candidate.name.label('name'),
            func.coalesce(func.count(Vote.id), 0).label('votes')
        )
        .outerjoin(
            Vote,
            (Vote.candidate_id == Candidate.id) & (Vote.election_id == election.id)
        )
        .filter(Candidate.election_id == election.id)
        .group_by(Candidate.id, Candidate.name)
        .order_by(func.coalesce(func.count(Vote.id), 0).desc())
        .all()
    )

    candidate_votes = [
        {'candidate_id': r.candidate_id, 'name': r.name, 'votes': int(r.votes)}
        for r in candidate_votes_rows
    ]

    # Participation over time (hour-buckets for current election)
    # Keep it lightweight for a demo; if you have lots of votes we can optimize later.
    hour_buckets = {}
    votes_ts = Vote.query.filter_by(election_id=election.id).order_by(Vote.timestamp.asc()).all()
    for v in votes_ts:
        if not v.timestamp:
            continue
        hour = v.timestamp.replace(minute=0, second=0, microsecond=0)
        hour_buckets[hour] = hour_buckets.get(hour, 0) + 1

    participation = [
        {'time': k.strftime('%Y-%m-%d %H:%M'), 'votes': int(count)}
        for k, count in sorted(hour_buckets.items())
    ]

    return jsonify({
        'active_election_title': election.title,
        'total_votes': total_votes,
        'online_voters': online_voters,
        'candidate_votes': candidate_votes,
        'participation': participation,
        'security_incidents': 0
    })

@admin_bp.route('/admin/live-stream')
@login_required
def live_stream():
    if not _require_admin():
        return jsonify({'error': 'Unauthorized'}), 403
        
    recent_votes = (
        Vote.query
        .order_by(Vote.timestamp.desc())
        .limit(10)
        .all()
    )
    stream_data = []
    for v in recent_votes:
        stream_data.append({
            'timestamp': v.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'voter_id': v.voter.voter_id,
            'voter_full_name': v.voter.full_name if v.voter else '',
            'candidate_name': v.candidate.name if v.candidate else 'Unknown',
            'result': 'Success',
            'checksum': v.checksum[:10] + '...'
        })
    return jsonify(stream_data)

@admin_bp.route('/admin/report')
@login_required
def report():
    if not _require_admin():
        return redirect(url_for('voting.dashboard'))

    election = _get_current_election()
    if not election:
        return render_template('admin_report.html', election=None, total_votes=0, candidate_votes=[])

    online_voters = User.query.filter_by(is_verified=True).count()
    total_votes = Vote.query.filter_by(election_id=election.id).count()

    candidate_votes_rows = (
        db.session.query(
            Candidate.id.label('candidate_id'),
            Candidate.name.label('name'),
            func.coalesce(func.count(Vote.id), 0).label('votes')
        )
        .outerjoin(
            Vote,
            (Vote.candidate_id == Candidate.id) & (Vote.election_id == election.id)
        )
        .filter(Candidate.election_id == election.id)
        .group_by(Candidate.id, Candidate.name)
        .order_by(func.coalesce(func.count(Vote.id), 0).desc())
        .all()
    )
    candidate_votes = [
        {'candidate_id': r.candidate_id, 'name': r.name, 'votes': int(r.votes)}
        for r in candidate_votes_rows
    ]

    return render_template(
        'admin_report.html',
        election=election,
        online_voters=online_voters,
        total_votes=total_votes,
        candidate_votes=candidate_votes
    )

@admin_bp.route('/admin/settings')
@login_required
def settings():
    if not _require_admin():
        return redirect(url_for('voting.dashboard'))

    elections = Election.query.order_by(Election.created_at.desc()).all()
    return render_template('admin_settings.html', elections=elections)

@admin_bp.route('/admin/create-election', methods=['POST'])
@login_required
def create_election():
    if not _require_admin():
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
