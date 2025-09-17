import os
import uuid
from flask import render_template, request, jsonify, session, send_file, flash, redirect, url_for
from flask_login import current_user, login_required
from app import app, db
from models import User, Video
from youtube_service import YouTubeService
from video_service import VideoService
import logging

youtube_service = YouTubeService()
video_service = VideoService()

@app.route('/')
def index():
    # Handle both authenticated and session-based users
    if current_user.is_authenticated:
        user = current_user
    else:
        # Fallback to session-based approach for backward compatibility
        if 'session_id' not in session:
            session['session_id'] = str(uuid.uuid4())
        
        user = User.query.filter_by(session_id=session['session_id']).first()
        if not user:
            user = User()
            user.session_id = session['session_id']
            user.username = f"Guest_{session['session_id'][:8]}"
            user.email = f"guest_{session['session_id'][:8]}@temp.local"
            db.session.add(user)
            db.session.commit()
    
    # Get user's videos
    videos = Video.query.filter_by(user_id=user.id).order_by(Video.created_at.desc()).limit(10).all()
    
    return render_template('index.html', user=user, videos=videos)

@app.route('/verify_subscription', methods=['POST'])
def verify_subscription():
    try:
        data = request.get_json()
        channel_url = data.get('channel_url', '').strip()
        
        if not channel_url:
            return jsonify({'error': 'Channel URL is required'}), 400
        
        # Get user
        if current_user.is_authenticated:
            user = current_user
        else:
            user = User.query.filter_by(session_id=session.get('session_id')).first()
            if not user:
                return jsonify({'error': 'User session not found'}), 400
        
        # Verify subscription
        is_subscribed = youtube_service.verify_subscription(channel_url)
        
        # Update user
        user.is_subscribed = is_subscribed
        user.last_verified = db.func.now()
        db.session.commit()
        
        return jsonify({
            'subscribed': is_subscribed,
            'message': 'Subscription verified successfully!' if is_subscribed else 'Please subscribe to the channel to unlock premium features.'
        })
        
    except Exception as e:
        logging.error(f"Error verifying subscription: {e}")
        return jsonify({'error': 'Failed to verify subscription'}), 500

@app.route('/generate_video', methods=['POST'])
def generate_video():
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        duration = int(data.get('duration', 30))
        fps = int(data.get('fps', 30))
        quality = data.get('quality', '480p')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Get user
        if current_user.is_authenticated:
            user = current_user
        else:
            user = User.query.filter_by(session_id=session.get('session_id')).first()
            if not user:
                return jsonify({'error': 'User session not found'}), 400
        
        # Check limits based on subscription
        if not user.is_subscribed:
            if duration > 30:
                return jsonify({'error': 'Non-subscribers are limited to 30 seconds'}), 400
            if fps > 30:
                return jsonify({'error': 'Non-subscribers are limited to 30fps'}), 400
            if quality not in ['480p']:
                return jsonify({'error': 'Non-subscribers are limited to 480p quality'}), 400
        else:
            if duration > 120:  # 2 minutes
                return jsonify({'error': 'Maximum duration is 2 minutes'}), 400
        
        # Create video record
        video = Video()
        video.user_id = user.id
        video.prompt = prompt
        video.duration = duration
        video.fps = fps
        video.quality = quality
        video.status = 'pending'
        db.session.add(video)
        db.session.commit()
        
        # Start video generation in background
        video_service.generate_video_async(video.id)
        
        return jsonify({
            'video_id': video.id,
            'message': 'Video generation started'
        })
        
    except Exception as e:
        logging.error(f"Error generating video: {e}")
        return jsonify({'error': 'Failed to start video generation'}), 500

@app.route('/video_status/<int:video_id>')
def video_status(video_id):
    try:
        video = Video.query.get_or_404(video_id)
        
        # Check if user owns this video
        if current_user.is_authenticated:
            user = current_user
        else:
            user = User.query.filter_by(session_id=session.get('session_id')).first()
        if not user or video.user_id != user.id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        return jsonify({
            'id': video.id,
            'status': video.status,
            'progress': video.progress,
            'error_message': video.error_message,
            'file_path': video.file_path
        })
        
    except Exception as e:
        logging.error(f"Error getting video status: {e}")
        return jsonify({'error': 'Failed to get video status'}), 500

@app.route('/download/<int:video_id>')
def download_video(video_id):
    try:
        video = Video.query.get_or_404(video_id)
        
        # Check if user owns this video
        if current_user.is_authenticated:
            user = current_user
        else:
            user = User.query.filter_by(session_id=session.get('session_id')).first()
        if not user or video.user_id != user.id:
            flash('Unauthorized access', 'error')
            return redirect(url_for('index'))
        
        if video.status != 'completed' or not video.file_path:
            flash('Video is not ready for download', 'error')
            return redirect(url_for('index'))
        
        if not os.path.exists(video.file_path):
            flash('Video file not found', 'error')
            return redirect(url_for('index'))
        
        return send_file(video.file_path, as_attachment=True, download_name=f'video_{video.id}.mp4')
        
    except Exception as e:
        logging.error(f"Error downloading video: {e}")
        flash('Failed to download video', 'error')
        return redirect(url_for('index'))

# Removed Socket.IO handlers for simplified polling approach
