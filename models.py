from app import db
from datetime import datetime
from sqlalchemy import func
from flask_login import UserMixin

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(128), unique=True, nullable=True)  # Keep for backward compatibility
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    profile_picture = db.Column(db.String(255))
    youtube_channel_id = db.Column(db.String(128))
    is_subscribed = db.Column(db.Boolean, default=False)
    last_verified = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=func.now())
    
    # Relationship to videos
    videos = db.relationship('Video', backref='user', lazy=True)

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    duration = db.Column(db.Integer)  # in seconds
    fps = db.Column(db.Integer)
    quality = db.Column(db.String(10))  # 480p, 720p, 1080p
    status = db.Column(db.String(20), default='pending')  # pending, generating, completed, failed
    progress = db.Column(db.Integer, default=0)  # 0-100
    file_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=func.now())
    completed_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
