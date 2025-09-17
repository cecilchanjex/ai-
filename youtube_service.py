import os
import logging
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

class YouTubeService:
    def __init__(self):
        self.api_key = os.getenv('YOUTUBE_API_KEY', 'your-youtube-api-key')
        self.target_channel_handle = '@mortviews12'  # Channel handle\n        self.target_channel_id = None  # Will be fetched dynamically
        
    def check_user_subscription(self, access_token):
        """
        Check if the authenticated user is subscribed to the target channel
        using their YouTube OAuth access token
        """
        try:
            # Build YouTube service with user's OAuth token
            from googleapiclient.discovery import build
            from googleapiclient.errors import HttpError
            import google.auth.transport.requests
            import google.oauth2.credentials
            
            # Create credentials from access token
            credentials = google.oauth2.credentials.Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            # Check if user is subscribed to target channel
            response = youtube.subscriptions().list(
                part='snippet',
                mine=True,
                forChannelId=self.target_channel_id,
                maxResults=1
            ).execute()
            
            # If items exist, user is subscribed
            is_subscribed = len(response.get('items', [])) > 0
            logging.info(f"User subscription check: {is_subscribed}")
            return is_subscribed
            
        except HttpError as e:
            logging.error(f"YouTube API error checking subscription: {e}")
            return False
        except Exception as e:
            logging.error(f"Error checking user subscription: {e}")
            return False
    
    def verify_subscription(self, user_channel_url):
        """
        Verify if a user is subscribed to the target channel
        Note: Due to YouTube API limitations, this is a simplified implementation
        In production, you would need OAuth2 flow to check user's subscriptions
        """
        try:
            # Extract channel ID from URL
            user_channel_id = self._extract_channel_id(user_channel_url)
            if not user_channel_id:
                return False
            
            # For now, we'll simulate subscription verification
            # In a real implementation, you would use OAuth2 to access user's subscription data
            youtube = build('youtube', 'v3', developerKey=self.api_key)
            
            # Check if the channel exists and is valid
            response = youtube.channels().list(
                part='snippet',
                id=user_channel_id
            ).execute()
            
            if response['items']:
                # For demo purposes, we'll return True if the channel exists
                # In production, implement proper OAuth2 subscription checking
                logging.info(f"Channel {user_channel_id} exists, assuming subscription")
                return True
            
            return False
            
        except HttpError as e:
            logging.error(f"YouTube API error: {e}")
            return False
        except Exception as e:
            logging.error(f"Error verifying subscription: {e}")
            return False
    
    def _extract_channel_id(self, channel_url):
        """Extract channel ID from various YouTube URL formats"""
        try:
            if '@' in channel_url:
                # Handle @username format
                username = channel_url.split('@')[1].split('/')[0]
                return self._get_channel_id_by_username(username)
            elif 'channel/' in channel_url:
                # Direct channel ID
                return channel_url.split('channel/')[1].split('/')[0]
            elif 'c/' in channel_url:
                # Custom channel URL
                custom_name = channel_url.split('c/')[1].split('/')[0]
                return self._get_channel_id_by_custom_name(custom_name)
            
            return None
        except Exception as e:
            logging.error(f"Error extracting channel ID: {e}")
            return None
    
    def _get_channel_id_by_username(self, username):
        """Get channel ID by username"""
        try:
            youtube = build('youtube', 'v3', developerKey=self.api_key)
            response = youtube.search().list(
                part='snippet',
                q=username,
                type='channel',
                maxResults=1
            ).execute()
            
            if response['items']:
                return response['items'][0]['snippet']['channelId']
            
            return None
        except Exception as e:
            logging.error(f"Error getting channel ID by username: {e}")
            return None
    
    def _get_channel_id_by_custom_name(self, custom_name):
        """Get channel ID by custom name"""
        try:
            youtube = build('youtube', 'v3', developerKey=self.api_key)
            response = youtube.channels().list(
                part='snippet',
                forUsername=custom_name
            ).execute()
            
            if response['items']:
                return response['items'][0]['id']
            
            return None
        except Exception as e:
            logging.error(f"Error getting channel ID by custom name: {e}")
            return None
    
    def _get_channel_id_by_handle(self, handle):
        """Get channel ID by handle like @mortviews12"""
        try:
            youtube = build('youtube', 'v3', developerKey=self.api_key)
            
            # Remove @ if present
            clean_handle = handle.replace('@', '')
            
            # Search for the channel
            response = youtube.search().list(
                part='snippet',
                q=clean_handle,
                type='channel',
                maxResults=10
            ).execute()
            
            # Look for exact match in results
            for item in response.get('items', []):
                # Check if the custom URL or title matches
                snippet = item['snippet']
                channel_id = snippet['channelId']
                
                # Get more details about this channel
                channel_response = youtube.channels().list(
                    part='snippet,brandingSettings',
                    id=channel_id
                ).execute()
                
                if channel_response.get('items'):
                    channel_data = channel_response['items'][0]
                    # Check if this matches our target (by title or custom URL)
                    title = channel_data['snippet'].get('title', '').lower()
                    custom_url = channel_data['snippet'].get('customUrl', '').lower()
                    
                    if (clean_handle.lower() in title or 
                        clean_handle.lower() in custom_url or
                        f'@{clean_handle.lower()}' == custom_url.lower()):
                        logging.info(f"Found channel ID {channel_id} for {handle}")
                        return channel_id
            
            logging.warning(f"Could not find exact match for channel {handle}")
            return None
            
        except Exception as e:
            logging.error(f"Error getting channel ID by handle: {e}")
            return None
