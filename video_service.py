import os
import time
import threading
import logging
import requests
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio
from app import db
from models import Video

class VideoService:
    def __init__(self):
        self.runway_api_key = os.getenv('RUNWAY_API_KEY', 'your-runway-api-key')
        self.api_base_url = 'https://api.runwayml.com/v1'
        
    def generate_video_async(self, video_id):
        """Start video generation in a background thread"""
        thread = threading.Thread(target=self._generate_video, args=(video_id,))
        thread.daemon = True
        thread.start()
    
    def _generate_video(self, video_id):
        """Generate video using AI service"""
        from app import app
        with app.app_context():
            try:
                video = Video.query.get(video_id)
                if not video:
                    logging.error(f"Video {video_id} not found")
                    return
                
                # Update status to generating
                video.status = 'generating'
                video.progress = 0
                db.session.commit()
                
                # Simulate AI video generation process
                # In production, replace this with actual API calls to Runway ML or similar service
                total_steps = 10
                for step in range(total_steps + 1):
                    time.sleep(2)  # Simulate processing time
                    
                    progress = int((step / total_steps) * 100)
                    video.progress = progress
                    db.session.commit()
                    
                    if step == total_steps:
                        break
                
                # Create actual video file
                os.makedirs('generated_videos', exist_ok=True)
                video_path = f'generated_videos/video_{video_id}.mp4'
                
                # Generate a simple video based on the prompt
                self._create_video_file(video.prompt, video.duration, video.fps, video.quality, video_path)
                
                # Update video record
                video.status = 'completed'
                video.progress = 100
                video.file_path = video_path
                video.completed_at = db.func.now()
                db.session.commit()
                
                logging.info(f"Video {video_id} generation completed successfully")
                
            except Exception as e:
                logging.error(f"Error generating video {video_id}: {e}")
                
                # Update video with error
                video = Video.query.get(video_id)
                if video:
                    video.status = 'failed'
                    video.error_message = str(e)
                    db.session.commit()
    
    def _create_video_file(self, prompt, duration, fps, quality, output_path):
        """Create a simple video file with text and colors based on the prompt"""
        try:
            # Video dimensions based on quality
            if quality == '1080p':
                width, height = 1920, 1080
            elif quality == '720p':
                width, height = 1280, 720
            else:  # 480p
                width, height = 854, 480
            
            # Total frames
            total_frames = duration * fps
            
            # Create frames
            frames = []
            
            # Generate color based on prompt keywords
            colors = self._get_colors_from_prompt(prompt)
            
            for frame_num in range(total_frames):
                # Create image
                img = Image.new('RGB', (width, height), colors[frame_num % len(colors)])
                draw = ImageDraw.Draw(img)
                
                # Try to use a system font, fallback to default
                try:
                    font_size = min(width, height) // 20
                    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
                except:
                    font = ImageFont.load_default()
                
                # Add text
                text_lines = [
                    f"AI Generated Video",
                    f"Prompt: {prompt[:40]}{'...' if len(prompt) > 40 else ''}",
                    f"Frame {frame_num + 1}/{total_frames}",
                    f"Quality: {quality} | FPS: {fps}"
                ]
                
                y_offset = height // 4
                for line in text_lines:
                    # Get text size
                    bbox = draw.textbbox((0, 0), line, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                    
                    # Center text
                    x = (width - text_width) // 2
                    y = y_offset
                    
                    # Draw text with outline
                    outline_color = (0, 0, 0) if sum(colors[frame_num % len(colors)]) > 400 else (255, 255, 255)
                    text_color = (255, 255, 255) if sum(colors[frame_num % len(colors)]) > 400 else (0, 0, 0)
                    
                    # Draw outline
                    for dx in [-1, 0, 1]:
                        for dy in [-1, 0, 1]:
                            if dx != 0 or dy != 0:
                                draw.text((x + dx, y + dy), line, font=font, fill=outline_color)
                    
                    # Draw main text
                    draw.text((x, y), line, font=font, fill=text_color)
                    y_offset += text_height + 10
                
                # Add some animation (moving circle)
                circle_x = int((frame_num / total_frames) * width)
                circle_y = height // 2
                circle_radius = 20
                draw.ellipse([circle_x - circle_radius, circle_y - circle_radius, 
                             circle_x + circle_radius, circle_y + circle_radius], 
                             fill=(255, 255, 0), outline=(255, 0, 0), width=3)
                
                # Convert to numpy array
                frame_array = np.array(img)
                frames.append(frame_array)
            
            # Save as MP4
            imageio.mimsave(output_path, frames, fps=fps, codec='libx264', quality=8)
            logging.info(f"Created video file: {output_path}")
            
        except Exception as e:
            logging.error(f"Error creating video file: {e}")
            # Create a minimal fallback file
            with open(output_path, 'w') as f:
                f.write(f"Video generation failed: {str(e)}")
            raise e
    
    def _get_colors_from_prompt(self, prompt):
        """Generate colors based on prompt keywords"""
        prompt_lower = prompt.lower()
        
        # Color mapping based on keywords
        color_mappings = {
            'sunset': [(255, 165, 0), (255, 69, 0), (255, 20, 147)],
            'ocean': [(0, 119, 190), (0, 180, 216), (144, 224, 239)],
            'forest': [(34, 139, 34), (0, 100, 0), (173, 255, 47)],
            'fire': [(255, 69, 0), (255, 140, 0), (255, 215, 0)],
            'night': [(25, 25, 112), (72, 61, 139), (123, 104, 238)],
            'space': [(0, 0, 0), (25, 25, 112), (138, 43, 226)],
            'rainbow': [(255, 0, 0), (255, 165, 0), (255, 255, 0), (0, 255, 0), (0, 0, 255), (75, 0, 130), (238, 130, 238)],
            'flower': [(255, 182, 193), (255, 105, 180), (255, 20, 147)],
            'dog': [(139, 69, 19), (160, 82, 45), (210, 180, 140)],
            'cat': [(128, 128, 128), (169, 169, 169), (255, 255, 255)],
        }
        
        # Find matching colors
        colors = [(70, 130, 180), (100, 149, 237), (135, 206, 250)]  # Default blue theme
        
        for keyword, keyword_colors in color_mappings.items():
            if keyword in prompt_lower:
                colors = keyword_colors
                break
        
        return colors
    
    def _call_runway_api(self, prompt, duration, fps, quality):
        """Call Runway ML API for video generation"""
        try:
            headers = {
                'Authorization': f'Bearer {self.runway_api_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'text_prompt': prompt,
                'duration': duration,
                'fps': fps,
                'resolution': quality,
                'model': 'gen2'
            }
            
            response = requests.post(
                f'{self.api_base_url}/generate',
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"API call failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            logging.error(f"Runway API error: {e}")
            raise e
