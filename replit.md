# Overview

This is an AI Video Generator web application built with Flask that allows users to create videos from text prompts using AI services. The application features a subscription-based model where users can verify their YouTube subscription to unlock premium features like longer video duration, higher quality, and faster processing. The system uses real-time WebSocket communication to provide live progress updates during video generation.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Template Engine**: Jinja2 templates with Bootstrap 5 for responsive UI
- **Real-time Communication**: Socket.IO for live progress updates during video generation
- **Client-side JavaScript**: Vanilla JavaScript for handling form submissions, WebSocket events, and UI interactions
- **Styling**: Custom CSS with CSS variables and gradient designs, Font Awesome icons

## Backend Architecture
- **Web Framework**: Flask with SQLAlchemy ORM for database operations
- **Real-time Features**: Flask-SocketIO for WebSocket communication
- **Session Management**: Flask sessions with UUID-based session IDs for user tracking
- **Background Processing**: Threading for asynchronous video generation tasks
- **Proxy Support**: ProxyFix middleware for deployment behind reverse proxies

## Data Storage
- **Database**: SQLite by default with PostgreSQL support via environment configuration
- **ORM**: SQLAlchemy with declarative base model
- **Connection Pooling**: Configured with pool recycling and pre-ping for reliability
- **Models**: User and Video entities with proper relationships and status tracking

## Authentication & Authorization
- **Session-based Authentication**: Uses Flask sessions with UUID session IDs
- **Subscription Verification**: YouTube API integration to verify channel subscriptions
- **Feature Gating**: Premium features unlocked based on subscription status
- **User Persistence**: Automatic user creation and session management

## Service Architecture
- **Video Service**: Handles AI video generation with progress tracking and status updates
- **YouTube Service**: Manages subscription verification using YouTube Data API v3
- **Asynchronous Processing**: Background threads for long-running video generation tasks
- **Progress Tracking**: Real-time progress updates via WebSocket emissions

# External Dependencies

## AI Video Generation
- **Runway ML API**: Primary AI service for text-to-video generation (configured but not fully implemented)
- **API Integration**: RESTful API calls with authentication via API keys

## YouTube Integration
- **YouTube Data API v3**: For channel verification and subscription checking
- **Google API Client**: Python library for YouTube API interactions
- **OAuth2 Flow**: Planned for accessing user subscription data (currently simplified)

## Database
- **SQLite**: Default development database
- **PostgreSQL**: Production database option via DATABASE_URL environment variable
- **SQLAlchemy**: ORM with connection pooling and engine optimization

## Frontend Libraries
- **Bootstrap 5**: UI framework for responsive design
- **Font Awesome 6**: Icon library for UI elements
- **Socket.IO**: Real-time bidirectional communication

## Infrastructure
- **Environment Configuration**: Environment variables for API keys and database URLs
- **Logging**: Python logging framework for debugging and monitoring
- **CORS**: Cross-origin resource sharing enabled for Socket.IO connections