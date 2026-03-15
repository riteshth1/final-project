from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..app import db
from ..models.election import Election
from ..models.candidate import Candidate
from ..models.vote import Vote
from datetime import datetime

voting_bp = Blueprint('voting', __name__)

@voting_bp.route('/dashboard')
@login_required
def dashboard():
    # Fetch active elections
    active_elections = Election.query.filter_by(is_active=True).all()
    # For now, just show the first active election or a mock one
    election = active_elections[0] if active_elections else None
    
    # Check if user has already voted in this election
    has_voted = False
    if election:
        has_voted = Vote.query.filter_by(user_id=current_user.id, election_id=election.id).first() is not None
        
    return render_template('voter_dashboard.html', election=election, has_voted=has_voted)

@voting_bp.route('/cast-vote', methods=['POST'])
@login_required
def cast_vote():
    election_id = request.form.get('election_id')
    candidate_id = request.form.get('candidate_id')
    
    if not election_id or not candidate_id:
        flash('Invalid vote submission.')
        return redirect(url_for('voting.dashboard'))
        
    # Check if user already voted
    existing_vote = Vote.query.filter_by(user_id=current_user.id, election_id=election_id).first()
    if existing_vote:
        flash('You have already cast your vote for this election.')
        return redirect(url_for('voting.dashboard'))
        
    # Create vote
    new_vote = Vote(
        user_id=current_user.id,
        election_id=election_id,
        candidate_id=candidate_id,
        timestamp=datetime.utcnow()
    )
    new_vote.checksum = new_vote.generate_checksum()
    
    db.session.add(new_vote)
    db.session.commit()
    
    flash('Your vote has been cast successfully!')
    return redirect(url_for('voting.vote_confirmation'))

@voting_bp.route('/vote-confirmation')
@login_required
def vote_confirmation():
    return render_template('vote_confirmation.html')
